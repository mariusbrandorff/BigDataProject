from argparse import ArgumentParser
from genericpath import isdir
import os
import subprocess


projects = {
    "Ingestion": {
        "prefix": "ingestion",
        "images": [
            {"name": "Biquote", "path": "./Biquote"},
            {"name": "OpenSkin", "path": "./OpenSkin"},
            {"name": "TCGDex", "path": "./TCGDex"},
            {"name": "Transformer", "path": "./Transformer"},
        ],
    },
    "External": {
        "prefix": "external",
        "images": [
            {"name": "Backend", "path": "./External/Backend"},
            {"name": "Cache", "path": "./External/Cache"},
            {"name": "Frontend", "path": "./Frontend"},
        ],
    },
    "Processing": {
        "prefix": "processing",
        "images": [
            {"name": "Analyser", "path": "./Analytical/Dockerfile.analyser"},
            {"name": "Trainer", "path": "./Analytical/Dockerfile.trainer"},
        ],
    },
}

REPOSITORY = str("ghcr.io/Official-Acki/BigDataProject".lower())


# Helper
def git(*args: str) -> str:
    return subprocess.check_output(
        ["git", *args], text=True, stderr=subprocess.DEVNULL
    ).strip()


# Main parts
def build_image(name: str, path: str, version: str, latest: bool) -> str | list[str]:
    print(f"Building {name}...")
    if not os.path.exists(path):
        print(f"Path {path} does not exist")
        raise Exception(f"Path {path} does not exist")

    tag = f"{REPOSITORY}/{name.lower()}:{version}"
    build = ["docker", "build", "-t", tag]

    if os.path.isdir(path):
        build.append(path)
    else:
        # Append the path and the file
        directory = os.path.dirname(path)
        build.extend(["-f", path, directory])

    print(" ".join(build))
    subprocess.run(build, check=True)

    print(f"{name} built")
    if latest:
        latest_tag = f"{REPOSITORY}/{name.lower()}:latest"
        subprocess.run(["docker", "tag", tag, latest_tag], check=True)
        print(f"{name} tagged with latesst")
        return [tag, latest_tag]
    return tag


def push_images(tags: list[str]):
    for tag in tags:
        print(f"Pushing: {tag}")
        subprocess.run(["docker", "push", tag], check=True)


def main(
    version: str | None = None,
    latest: bool = False,
    force: bool = False,
    specific_image: str | None = None,
):
    # Check if git is clean
    status = git("status", "--porcelain")
    if status and not force:
        raise RuntimeError(
            "Git dirty, not building. Ensure no conflicts with main and commit first."
        )

    commit_hash = git("rev-parse", "--short=12", "HEAD")
    image_ver = version or commit_hash
    print(f"Version will be: {image_ver}")

    tags: list[str] = []

    for key, group in projects.items():
        print(f"{key}:")
        for image in group["images"]:
            image_name = image["name"]
            if (
                specific_image is not None
                and specific_image.lower() != image_name.lower()
            ):
                continue
            print(f"  {image_name}")
            tag = build_image(
                f"{group['prefix']}-{image_name}", image["path"], image_ver, latest
            )
            print(f"HERE: {tag}")
            if isinstance(tag, list):
                tags.extend(tag)
            else:
                tags.append(tag)

    print("Tags: \n" + "\n".join(tags))
    push = input(f"Push {len(tags)} images? (y/n) ").lower()
    if push == "y":
        push_images(tags)


if __name__ == "__main__":
    parser = ArgumentParser("", description="Build and push all images")
    parser.add_argument(
        "-v",
        "--version",
        help="Version to use for images (Defaults to git commit hash)",
        default=None,
    )
    parser.add_argument(
        "-l",
        "--latest",
        help="Tag with latest (Without this it just uses version)",
        action="store_true",
    )
    parser.add_argument(
        "-f",
        "--force",
        help="Force (Ignores the git clean check, use sparingly)",
        action="store_true",
    )
    parser.add_argument("-i", "--image", help="Specify an image to build", default=None)

    args = parser.parse_args()

    print(f"'{args.image}'")
    main(args.version, args.latest, args.force, args.image)
