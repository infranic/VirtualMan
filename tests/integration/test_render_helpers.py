import importlib.util
from pathlib import Path


SCRIPT = Path(__file__).parents[2] / "skills/create-digital-human-video/scripts/render.py"
SPEC = importlib.util.spec_from_file_location("virtualman_render", SCRIPT)
render = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(render)


def test_has_failed_finds_nested_terminal_state():
    assert render.has_failed({"data": {"status": "failed"}})
    assert not render.has_failed({"data": {"status": "processing"}})


def test_request_headers_never_adds_empty_token():
    assert render.request_headers("") == {}
    assert render.request_headers("secret") == {"Authorization": "Bearer secret"}


def test_media_type_matches_supported_extensions():
    assert render.media_type(Path("avatar.mov")) == "video/quicktime"
    assert render.media_type(Path("speech.m4a")) == "audio/mp4"
