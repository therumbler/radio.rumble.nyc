"""a module that attaches images to audio files"""

import logging
import os
import re
import sys
from typing import List, Optional

from mutagen.mp4 import MP4, MP4Cover, AtomDataType
from mutagen.id3 import ID3, APIC, error
from mutagen.mp3 import MP3

logger = logging.getLogger(__name__)

BASE_URL = "./public/"


def _filepath_to_episode_number_words(filepath) -> Optional[int]:
    number_words: List[str] = [
        "one",
        "two",
        "three",
        "four",
        "five",
        "six",
        "seven",
        "eight",
        "nine",
        "ten",
    ]
    for w in number_words:
        pattern = rf"ep.+\-({w})"
        match = re.search(pattern, filepath)
        if match:
            word = match.group(1)
            return number_words.index(word) + 1
    return None


def _filepath_to_episode_number(filepath) -> Optional[int]:
    episode_number = _filepath_to_episode_number_words(filepath)
    if episode_number:
        return episode_number
    pattern = r"\-(\d+)"
    match = re.search(pattern, filepath)
    if match:
        return int(match.group(1))
    return None


def _match_audio_to_image_filepath(audio_file_path, image_filepath):
    image_episode_number = _filepath_to_episode_number(image_filepath)
    if image_episode_number:
        audio_episode_number = _filepath_to_episode_number(audio_file_path)
        if image_episode_number == audio_episode_number:
            return True
    # try to use YYYYMMDD in the filepaths to match
    audio_date_match = re.search(r"(\d{4})(\d{2})(\d{2})", audio_file_path)
    image_date_match = re.search(r"(\d{4})(\d{2})(\d{2})", image_filepath)
    if audio_date_match and image_date_match:
        return audio_date_match.group() == image_date_match.group()
    return False


def _audio_filepath_to_image(audio_filepath):
    for dir_name, _dirs, files in os.walk("./public/images"):
        for filename in files:
            image_filepath = f"{dir_name.replace('/public', '')}/{filename}"
            if _match_audio_to_image_filepath(audio_filepath, image_filepath):
                return f"{BASE_URL}/{image_filepath.replace('./', '')}"


def _get_image_type_from_path(filepath):
    """
    Get the image type from the file path.
    """
    image_type = None
    if filepath.endswith(".jpg"):
        image_type = AtomDataType.JPEG
    if filepath.endswith(".jpeg"):
        image_type = AtomDataType.JPEG
    elif filepath.endswith(".png"):
        image_type = AtomDataType.PNG
    elif filepath.endswith(".gif"):
        image_type = AtomDataType.GIF
    else:
        logger.error("Unsupported image type: %s", filepath)
    return image_type


def _update_audio_file_with_image(audio_file_path):
    image_path = _audio_filepath_to_image(audio_file_path)
    if not image_path:
        logger.error("Image not found for %s", audio_file_path)
        return
    if audio_file_path.endswith(".mp4") or audio_file_path.endswith(".m4a"):
        return _update_mp4_audio_file_with_image(audio_file_path, image_path)
    if audio_file_path.endswith(".mp3"):
        return _update_mp3_audio_file_with_image(audio_file_path, image_path)
    logger.error("Unsupported audio type: %s", audio_file_path)


def _update_mp3_audio_file_with_image(audio_file_path, image_path):
    audio_file = MP3(audio_file_path, ID3=ID3)

    imageformat = _get_image_type_from_path(image_path)
    if imageformat == AtomDataType.JPEG:
        mime_type = "image/jpeg"
    elif imageformat == AtomDataType.PNG:
        mime_type = "image/png"
    elif imageformat == AtomDataType.GIF:
        mime_type = "image/gif"
    else:
        logger.error("Unsupported image type: %s", image_path)
        return
    logger.info("updating %s with image %s", audio_file_path, image_path)
    # Add an ID3 tag if the file doesn't already have one
    try:
        audio_file.add_tags()
    except error:
        pass
    with open(image_path, "rb") as img_file:
        image_data = img_file.read()

        apic = APIC(
            encoding=3,  # 3 is for utf-8
            mime=mime_type,
            type=3,  # 3 is for the cover(front) image
            desc="Cover",
            data=image_data,
        )
        audio_file.tags.add(apic)
        audio_file.save(v2_version=3)  # Save as ID3v2.3 for better compatibility


def _update_mp4_audio_file_with_image(audio_file_path, image_path):
    audio_file = MP4(audio_file_path)
    try:
        if audio_file["covr"]:
            logger.info("File already has covr. Not updating: %s", audio_file_path)
            return
    except KeyError:
        pass
    logger.info("updating %s with image %s", audio_file_path, image_path)
    with open(image_path, "rb") as img_file:
        image_data = img_file.read()
        imageformat = _get_image_type_from_path(image_path)
        cover = MP4Cover(
            image_data,
            imageformat=imageformat,
        )

        audio_file["covr"] = [cover]
        audio_file.save()


def process_audio_paths(paths):
    """
    Process a list of audio file paths and update each audio file with its corresponding image URL.
    """
    audio_files = []
    for audio_path in paths:
        _update_audio_file_with_image(audio_path)

    return audio_files


def main():
    # Example usage
    logging.basicConfig(level=logging.DEBUG, stream=sys.stdout)
    audio_paths = [
        # "./audio/radio-rumble-ep-8-springtime-house.m4a",
        # "./audio/radio-rumble-ep-10-virgos-groove-2025.m4a"
        "./audio/radio-rumble-ep-11-it-is-winter-so-it-gets-dark.mp3"
    ]
    process_audio_paths(audio_paths)


if __name__ == "__main__":
    main()
