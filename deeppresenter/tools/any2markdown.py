import base64
import os
import re
import uuid
from pathlib import Path

from fastmcp import FastMCP
from markitdown import MarkItDown
from PIL import Image

from deeppresenter.utils.log import set_logger, warning
from deeppresenter.utils.mineru_api import parse_pdf_offline, parse_pdf_online
from deeppresenter.utils.workspace import workspace_path

mcp = FastMCP(name="Any2Markdown")

IMAGE_EXTENSIONS = [
    "bmp",
    "jpg",
    "jpeg",
    "pgm",
    "png",
    "ppm",
    "tif",
    "tiff",
    "webp",
]
MINERU_API_URL = os.getenv("MINERU_API_URL", None)
MINERU_API_KEY = os.getenv("MINERU_API_KEY", None)
if os.getenv("OFFLINE_MODE", False):
    if MINERU_API_KEY is not None:
        warning(
            "MINERU_API_KEY is ignored when OFFLINE_MODE is True, set `MINERU_API_URL` instead"
        )
        MINERU_API_KEY = None


@mcp.tool()
async def convert_to_markdown(file_path: str, output_folder: str) -> dict:
    """Convert a file to markdown, it could accept pdf, docx, doc, etc.
    Args:
        file_path: The path of the file to be converted
        output_folder: The folder to save the converted markdown and images, should be empty or not exist

    Returns:
        The converted results, with file saved to the specified path
    """

    file_path = str(workspace_path(file_path))
    if not Path(file_path).is_file():
        raise FileNotFoundError(file_path)
    output_path = workspace_path(output_folder)
    output_path.mkdir(parents=True, exist_ok=True)
    if any(output_path.iterdir()):
        raise FileExistsError(f"Output folder {output_folder} is not empty")

    markdown_file = output_path / f"{Path(file_path).stem}.md"

    if file_path.lower().endswith(".pdf") and (MINERU_API_KEY or MINERU_API_URL):
        if MINERU_API_KEY:
            await parse_pdf_online(file_path, str(output_path), MINERU_API_KEY)
        elif MINERU_API_URL:
            await parse_pdf_offline(file_path, str(output_path), MINERU_API_URL)
        documents = [
            item for item in output_path.iterdir() if item.suffix.lower() == ".md"
        ]
        if len(documents) != 1:
            raise ValueError("Expected exactly one Markdown document from MinerU")
        documents[0].rename(markdown_file)
        with open(str(markdown_file), encoding="utf-8") as f:
            markdown = f.read()
    else:
        conver_result = MarkItDown().convert_local(file_path, keep_data_uris=True)
        markdown = parse_base64_images(
            conver_result.text_content, output_path / "images"
        )

    for match in re.findall(r"!\[.*?\]\((.*?)\)", markdown):
        local_path = match.split()[0].strip("\"'")
        image = (output_path / local_path).resolve()
        if image.is_relative_to(output_path) and image.is_file():
            markdown = markdown.replace(local_path, str(image))
    with open(str(markdown_file), "w", encoding="utf-8") as f:
        f.write(markdown)

    images = output_path.glob("images/*")
    images_with_info = []
    for img_path in images:
        try:
            with Image.open(img_path) as img:
                images_with_info.append((img_path, *img.size))
        except Exception:
            continue

    images_with_info.sort(key=lambda x: int(x[1]), reverse=True)

    return {
        "success": True,
        "markdown_file": str(markdown_file),
        "images": f"Found {len(images_with_info)} images\n"
        + "".join([f"- {img[0]}: {img[1]}x{img[2]}\n" for img in images_with_info]),
    }


def parse_base64_images(markdown: str, image_dir: Path) -> str:
    """Save base64 images to local, and convert those links to local paths"""
    image_dir.mkdir(exist_ok=True, parents=True)
    for image_match in re.finditer(
        r"!\[([^\]]*)\]\((data:image/([^;]+);base64,([^)]+))\)", markdown
    ):
        _, data_uri, image_format, base64_data = image_match.groups()

        if image_format.lower() not in IMAGE_EXTENSIONS:
            markdown = markdown.replace(image_match.group(0), "")
            warning(f"Unsupported image format: {image_format}, image will be ignored")
            continue

        image_data = base64.b64decode(base64_data)
        image_path = image_dir / (uuid.uuid4().hex[:4] + "." + image_format)

        with open(image_path, "wb") as f:
            f.write(image_data)

        # Replace data URI with relative path
        markdown = markdown.replace(data_uri, str(image_path))

    return markdown


if __name__ == "__main__":
    work_dir = Path(os.environ["WORKSPACE"])
    assert work_dir.exists(), f"Workspace {work_dir} does not exist."
    os.chdir(work_dir)
    set_logger(
        f"any2markdown-{work_dir.stem}", work_dir / ".history" / "any2markdown.log"
    )

    mcp.run(show_banner=False)
