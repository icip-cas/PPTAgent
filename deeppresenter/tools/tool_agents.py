import base64
import os
from pathlib import Path

import httpx
from binaryornot.check import is_binary
from fastmcp import FastMCP
from PIL import Image

from deeppresenter.utils.config import DeepPresenterConfig
from deeppresenter.utils.constants import PIXEL_MULTIPLE
from deeppresenter.utils.log import debug, set_logger
from deeppresenter.utils.workspace import workspace_path

mcp = FastMCP(name="ToolAgents")

LLM_CONFIG = DeepPresenterConfig.load_from_file(os.getenv("CONFIG_FILE"))


if LLM_CONFIG.t2i_model is not None:

    @mcp.tool(
        description=f"Generate an image and save it to the specified path.\n\n"
        f"Args:\n"
        f"    prompt: Text description of the image to generate. Should be detailed and specific, but do not include aspect ratio.\n"
        f"    width: Width of the image in pixels, must be a multiple of {PIXEL_MULTIPLE}\n"
        f"    height: Height of the image in pixels, must be a multiple of {PIXEL_MULTIPLE}\n"
        f"    path: Full path where the image should be saved"
    )
    async def image_generation(prompt: str, width: int, height: int, path: str) -> str:
        path = str(workspace_path(path))
        response = await LLM_CONFIG.t2i_model.generate_image(
            prompt=prompt, width=width, height=height
        )

        image_b64 = response.data[0].b64_json
        image_url = response.data[0].url

        # Create directory if it doesn't exist
        Path(path).parent.mkdir(parents=True, exist_ok=True)

        if image_b64:
            # Decode base64 image data
            image_bytes = base64.b64decode(image_b64)
        elif image_url:
            async with httpx.AsyncClient() as client:
                response = await client.get(image_url)
                response.raise_for_status()
                image_bytes = response.content
        else:
            raise ValueError("Empty Response")

        # Save image to specified path
        with open(path, "wb") as file:
            file.write(image_bytes)

        debug(
            f"Image generated: prompt='{prompt}', size=({width}x{height}), saved to '{path}'"
        )
        return "Image generated successfully, saved to " + path


_CAPTION_SYSTEM = """
You are a helpful assistant that can describe the main content of the image in less than 50 words, avoiding unnecessary details or comments.
Additionally, classify the image as 'Table', 'Chart', 'Landscape', 'Diagram', 'Banner', 'Background', 'Icon', 'Logo', etc. or 'Picture' if it cannot be classified as one of the above.
Give your answer in the following format:
<type>:<description>
Example Output:
Chart: Bar graph showing quarterly revenue growth over five years. Color-coded bars represent different product lines. Notable spike in Q4 of the most recent year, with a dotted line indicating industry average for comparison
Now give your answer in one sentence only, without line breaks:
"""


if LLM_CONFIG.vision_model is not None:

    @mcp.tool()
    async def image_caption(image_path: str) -> dict:
        """
        Generate a caption for the image, including its type and a brief description.

        Args:
            image_path: The path to the image to caption.

        Returns:
            The caption and size for the image
        """
        image_path = str(workspace_path(image_path))
        if not Path(image_path).is_file():
            raise FileNotFoundError(image_path)
        with Image.open(image_path) as img:
            img.verify()
            size = img.size
        with open(image_path, "rb") as f:
            image_b64 = (
                f"data:image/jpeg;base64,{base64.b64encode(f.read()).decode('utf-8')}"
            )
        response = await LLM_CONFIG.vision_model.run(
            messages=[
                {"role": "system", "content": _CAPTION_SYSTEM},
                {
                    "role": "user",
                    "content": [{"type": "image_url", "image_url": {"url": image_b64}}],
                },
            ],
        )

        debug(
            f"Image captioned: path='{image_path}', caption='{response.choices[0].message.content}'"
        )
        return {
            "size": size,
            "caption": response.choices[0].message.content,
        }


_SUMMARY_SYSTEM = """
You are a professional document analyst that generates reports based on specific tasks

Instructions:
1. Thoroughly analyze the provided document and extract key information relevant to the specified task.
2. Create a comprehensive yet concise summary report, prioritizing presenting key methodologies, critical findings, and relevant data points to support an in-depth understanding.
3. Use clear Markdown formatting with logical headers and structure.

Important: Only respond with content directly related to the task and document analysis. Do not add external information, or offer any additional advice and help.
"""


if LLM_CONFIG.multiagent_mode:

    @mcp.tool()
    async def document_summary(task: str, document_path: str) -> str:
        """
        Generate a report according to the given task and long document.

        Args:
            task: The specific task or objective for the report
            document_path: Path to the pure text document to be analyzed.

        Returns:
            A structured summary report in Markdown format based on the task and document content
        """
        document_path = str(workspace_path(document_path))
        if not Path(document_path).is_file():
            raise FileNotFoundError(document_path)
        assert not is_binary(document_path), (
            "Provided document is a binary file, expected text"
        )
        with open(document_path, encoding="utf-8") as f:
            document = f.read()
        response = await LLM_CONFIG.long_context_model.run(
            messages=[
                {"role": "system", "content": _SUMMARY_SYSTEM},
                {
                    "role": "user",
                    "content": f"Task: {task}\nDocument: {document}",
                },
            ],
        )
        report = response.choices[0].message.content
        debug(
            f"Document analyzed: path='{document_path}', task='{task}', report='{report}'"
        )
        return report


if __name__ == "__main__":
    work_dir = Path(os.environ["WORKSPACE"])
    assert work_dir.exists(), f"Workspace {work_dir} does not exist."
    os.chdir(work_dir)
    set_logger(
        f"tool_agents-{work_dir.stem}", work_dir / ".history" / "tool_agents.log"
    )

    mcp.run(show_banner=False)
