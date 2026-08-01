import importlib
import json
import sys
from pathlib import Path

import httpx
import pytest
import respx


GATEWAY_DIR = Path(__file__).resolve().parent
if str(GATEWAY_DIR) not in sys.path:
    sys.path.insert(0, str(GATEWAY_DIR))


@pytest.fixture()
def gateway_app(tmp_path, monkeypatch):
    monkeypatch.setenv("GATEWAY_TOKEN", "test-token")
    monkeypatch.setenv("PUBLIC_RESULTS", "false")
    monkeypatch.setenv("TTS_URL", "http://duix-tts:8080")
    monkeypatch.setenv("F2F_URL", "http://duix-f2f:8383")
    monkeypatch.setenv("DUIX_TEMP_DIR", str(tmp_path))
    monkeypatch.setenv("DUIX_RESULT_DIR", str(tmp_path / "result"))
    monkeypatch.setenv("VOICE_ORIGIN_DIR", str(tmp_path / "voice" / "origin_audio"))
    monkeypatch.setenv("TTS_ORIGIN_AUDIO_PREFIX", "origin_audio")
    monkeypatch.setenv("MAX_AUDIO_DOWNLOAD_MB", "1")
    monkeypatch.setenv("MAX_VIDEO_DOWNLOAD_MB", "1")

    sys.modules.pop("main", None)
    main = importlib.import_module("main")
    return main.app


@pytest.fixture()
def temp_dir(gateway_app):
    main = sys.modules["main"]
    return main.TEMP_DIR


@pytest.fixture()
def result_dir(gateway_app):
    main = sys.modules["main"]
    return main.RESULT_DIR


@pytest.fixture()
def main_module(gateway_app):
    return sys.modules["main"]


@pytest.mark.asyncio
@respx.mock
async def test_video_from_url_downloads_files_and_submits_local_names(gateway_app):
    audio_url = "https://assets.example.com/out.wav"
    video_url = "https://assets.example.com/input.mp4"

    respx.get(audio_url).mock(
        return_value=httpx.Response(
            200,
            headers={"content-type": "audio/wav"},
            content=b"audio-bytes",
        )
    )
    respx.get(video_url).mock(
        return_value=httpx.Response(
            200,
            headers={"content-type": "video/mp4"},
            content=b"video-bytes",
        )
    )
    submit_route = respx.post("http://duix-f2f:8383/easy/submit").mock(
        return_value=httpx.Response(200, json={"status": "submitted"})
    )

    transport = httpx.ASGITransport(app=gateway_app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/jobs/video-from-url",
            headers={"Authorization": "Bearer test-token"},
            json={
                "audio_url": audio_url,
                "video_url": video_url,
                "code": "job-123",
                "chaofen": 0,
                "watermark_switch": 0,
                "pn": 1,
            },
        )

    assert response.status_code == 200
    body = response.json()
    assert body["code"] == "job-123"
    assert body["job_id"] == "job-123"
    assert body["duix"] == {"status": "submitted"}
    assert body["audio_file"].endswith(".wav")
    assert body["video_file"].endswith(".mp4")

    submitted = json.loads(submit_route.calls.last.request.content)
    assert submitted == {
        "audio_url": body["audio_file"],
        "video_url": body["video_file"],
        "code": "job-123",
        "chaofen": 0,
        "watermark_switch": 0,
        "pn": 1,
    }


@pytest.mark.asyncio
async def test_video_from_url_rejects_non_http_urls(gateway_app):
    transport = httpx.ASGITransport(app=gateway_app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/jobs/video-from-url",
            headers={"Authorization": "Bearer test-token"},
            json={
                "audio_url": "file:///tmp/out.wav",
                "video_url": "https://assets.example.com/input.mp4",
            },
        )

    assert response.status_code == 400
    assert response.json()["detail"] == "URL must be http or https"


@pytest.mark.asyncio
async def test_video_from_url_rejects_unexpected_content_type(gateway_app):
    with respx.mock(assert_all_called=False) as router:
        router.get("https://assets.example.com/out.wav").mock(
            return_value=httpx.Response(
                200,
                headers={"content-type": "text/plain"},
                content=b"not-audio",
            )
        )
        submit_route = router.post("http://duix-f2f:8383/easy/submit").mock(
            return_value=httpx.Response(200, json={"status": "submitted"})
        )

        transport = httpx.ASGITransport(app=gateway_app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.post(
                "/jobs/video-from-url",
                headers={"Authorization": "Bearer test-token"},
                json={
                    "audio_url": "https://assets.example.com/out.wav",
                    "video_url": "https://assets.example.com/input.mp4",
                },
            )

        assert response.status_code == 400
        assert response.json()["detail"] == "Remote file content type is not allowed"
        assert not submit_route.called


@pytest.mark.asyncio
async def test_upload_file_saves_audio_to_temp_and_returns_local_name(gateway_app, temp_dir):
    transport = httpx.ASGITransport(app=gateway_app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/files/upload",
            headers={"Authorization": "Bearer test-token"},
            data={"kind": "audio"},
            files={"file": ("voice.wav", b"audio-bytes", "audio/wav")},
        )

    assert response.status_code == 200
    body = response.json()
    assert body["kind"] == "audio"
    assert body["filename"].endswith(".wav")
    assert body["size"] == len(b"audio-bytes")
    assert (temp_dir / body["filename"]).read_bytes() == b"audio-bytes"


@pytest.mark.asyncio
async def test_upload_file_rejects_video_with_audio_kind(gateway_app):
    transport = httpx.ASGITransport(app=gateway_app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/files/upload",
            headers={"Authorization": "Bearer test-token"},
            data={"kind": "audio"},
            files={"file": ("input.mp4", b"video-bytes", "video/mp4")},
        )

    assert response.status_code == 400
    assert response.json()["detail"] == "Unsupported file extension. Allowed: .m4a, .mp3, .wav"


@pytest.mark.asyncio
async def test_talking_head_from_text_extracts_reference_audio_and_submits_job(
    gateway_app,
    main_module,
    temp_dir,
    monkeypatch,
):
    def fake_extract(video_path, audio_path):
        assert video_path.suffix == ".mp4"
        audio_path.write_bytes(b"reference-audio")

    monkeypatch.setattr(main_module, "extract_reference_audio", fake_extract, raising=False)

    with respx.mock(assert_all_called=False) as router:
        preprocess_route = router.post("http://duix-tts:8080/v1/preprocess_and_tran").mock(
            return_value=httpx.Response(
                200,
                json={
                    "asr_format_audio_url": "/code/data/origin_audio/ref-asr.wav",
                    "reference_audio_text": "原始参考音频文本",
                },
            )
        )
        invoke_route = router.post("http://duix-tts:8080/v1/invoke").mock(
            return_value=httpx.Response(
                200,
                headers={"content-type": "audio/wav"},
                content=b"generated-audio",
            )
        )
        submit_route = router.post("http://duix-f2f:8383/easy/submit").mock(
            return_value=httpx.Response(200, json={"status": "submitted"})
        )

        transport = httpx.ASGITransport(app=gateway_app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.post(
                "/jobs/talking-head-from-text",
                headers={"Authorization": "Bearer test-token"},
                data={
                    "text": "你好，这是新的口播内容。",
                    "code": "talk-123",
                    "lang": "zh",
                },
                files={"video": ("reference.mp4", b"video-bytes", "video/mp4")},
            )

    assert response.status_code == 200
    body = response.json()
    assert body["code"] == "talk-123"
    assert body["job_id"] == "talk-123"
    assert body["video_file"].endswith(".mp4")
    assert body["audio_file"].endswith(".wav")
    assert body["duix"] == {"status": "submitted"}
    assert (temp_dir / body["audio_file"]).read_bytes() == b"generated-audio"

    preprocess_payload = json.loads(preprocess_route.calls.last.request.content)
    assert preprocess_payload["format"] == "wav"
    assert preprocess_payload["lang"] == "zh"
    assert preprocess_payload["reference_audio"].startswith("origin_audio/")

    invoke_payload = json.loads(invoke_route.calls.last.request.content)
    assert invoke_payload["text"] == "你好，这是新的口播内容。"
    assert invoke_payload["reference_audio"] == "/code/data/origin_audio/ref-asr.wav"
    assert invoke_payload["reference_text"] == "原始参考音频文本"

    submit_payload = json.loads(submit_route.calls.last.request.content)
    assert submit_payload == {
        "audio_url": body["audio_file"],
        "video_url": body["video_file"],
        "code": "talk-123",
        "chaofen": 0,
        "watermark_switch": 0,
        "pn": 1,
    }


@pytest.mark.asyncio
async def test_talking_head_from_text_returns_tts_preprocess_error(
    gateway_app,
    main_module,
    monkeypatch,
):
    def fake_extract(video_path, audio_path):
        audio_path.write_bytes(b"reference-audio")

    monkeypatch.setattr(main_module, "extract_reference_audio", fake_extract, raising=False)

    with respx.mock(assert_all_called=False) as router:
        router.post("http://duix-tts:8080/v1/preprocess_and_tran").mock(
            return_value=httpx.Response(200, json={"code": -1, "msg": "file not exists"})
        )

        transport = httpx.ASGITransport(app=gateway_app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.post(
                "/jobs/talking-head-from-text",
                headers={"Authorization": "Bearer test-token"},
                data={"text": "你好", "lang": "zh"},
                files={"video": ("reference.mp4", b"video-bytes", "video/mp4")},
            )

    assert response.status_code == 502
    assert response.json()["detail"] == "TTS preprocessing failed: file not exists"


@pytest.mark.asyncio
async def test_talking_head_from_audio_saves_files_and_submits_job(gateway_app, temp_dir):
    with respx.mock(assert_all_called=False) as router:
        submit_route = router.post("http://duix-f2f:8383/easy/submit").mock(
            return_value=httpx.Response(200, json={"status": "submitted"})
        )

        transport = httpx.ASGITransport(app=gateway_app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.post(
                "/jobs/talking-head-from-audio",
                headers={"Authorization": "Bearer test-token"},
                data={
                    "code": "audio-talk-123",
                    "chaofen": 0,
                    "watermark_switch": 0,
                    "pn": 1,
                },
                files={
                    "audio": ("speech.wav", b"audio-bytes", "audio/wav"),
                    "video": ("reference.mp4", b"video-bytes", "video/mp4"),
                },
            )

    assert response.status_code == 200
    body = response.json()
    assert body["code"] == "audio-talk-123"
    assert body["job_id"] == "audio-talk-123"
    assert body["audio_file"].endswith(".wav")
    assert body["video_file"].endswith(".mp4")
    assert body["duix"] == {"status": "submitted"}
    assert (temp_dir / body["audio_file"]).read_bytes() == b"audio-bytes"
    assert (temp_dir / body["video_file"]).read_bytes() == b"video-bytes"

    submit_payload = json.loads(submit_route.calls.last.request.content)
    assert submit_payload == {
        "audio_url": body["audio_file"],
        "video_url": body["video_file"],
        "code": "audio-talk-123",
        "chaofen": 0,
        "watermark_switch": 0,
        "pn": 1,
    }


@pytest.mark.asyncio
async def test_talking_head_from_audio_rejects_wrong_audio_type(gateway_app):
    transport = httpx.ASGITransport(app=gateway_app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/jobs/talking-head-from-audio",
            headers={"Authorization": "Bearer test-token"},
            data={"code": "audio-talk-123"},
            files={
                "audio": ("speech.txt", b"not-audio", "text/plain"),
                "video": ("reference.mp4", b"video-bytes", "video/mp4"),
            },
        )

    assert response.status_code == 400
    assert response.json()["detail"] == "Unsupported file extension. Allowed: .m4a, .mp3, .wav"


@pytest.mark.asyncio
async def test_query_job_uses_job_id_as_duix_code(gateway_app):
    with respx.mock(assert_all_called=False) as router:
        query_route = router.get("http://duix-f2f:8383/easy/query").mock(
            return_value=httpx.Response(200, json={"status": "done"})
        )

        transport = httpx.ASGITransport(app=gateway_app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get(
                "/jobs/audio-talk-123",
                headers={"Authorization": "Bearer test-token"},
            )

    assert response.status_code == 200
    assert response.json() == {
        "job_id": "audio-talk-123",
        "duix": {"status": "done"},
        "result_file": None,
        "result_url": None,
    }
    assert query_route.calls.last.request.url.params["code"] == "audio-talk-123"


@pytest.mark.asyncio
async def test_query_job_normalizes_existing_result_file(gateway_app, result_dir):
    result_dir.mkdir(parents=True, exist_ok=True)
    (result_dir / "finished.mp4").write_bytes(b"video-bytes")
    with respx.mock(assert_all_called=False) as router:
        router.get("http://duix-f2f:8383/easy/query").mock(
            return_value=httpx.Response(200, json={"status": "done", "path": "/data/result/finished.mp4"})
        )
        transport = httpx.ASGITransport(app=gateway_app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get(
                "/jobs/job-123", headers={"Authorization": "Bearer test-token"}
            )

    assert response.status_code == 200
    assert response.json()["result_file"] == "finished.mp4"
    assert response.json()["result_url"] == "/preview/result/finished.mp4"


@pytest.mark.asyncio
async def test_health_requires_every_target_for_ready(gateway_app, main_module, monkeypatch):
    checks = iter([True, False, True])

    async def fake_probe(url):
        return next(checks)

    monkeypatch.setattr(main_module, "tcp_probe", fake_probe)
    transport = httpx.ASGITransport(app=gateway_app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/health", headers={"Authorization": "Bearer test-token"})

    assert response.json()["status"] == "degraded"
    assert response.json()["ready"] is False


@pytest.mark.asyncio
async def test_preview_serves_result_file_with_query_token(gateway_app, result_dir):
    result_dir.mkdir(parents=True, exist_ok=True)
    (result_dir / "talk.mp4").write_bytes(b"video-bytes")

    transport = httpx.ASGITransport(app=gateway_app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/preview/result/talk.mp4?token=test-token")

    assert response.status_code == 200
    assert response.content == b"video-bytes"
    assert response.headers["content-type"].startswith("video/mp4")


@pytest.mark.asyncio
async def test_preview_result_file_requires_auth_by_default(gateway_app, result_dir):
    result_dir.mkdir(parents=True, exist_ok=True)
    (result_dir / "talk.mp4").write_bytes(b"video-bytes")

    transport = httpx.ASGITransport(app=gateway_app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/preview/result/talk.mp4")

    assert response.status_code == 401
    assert response.json()["detail"] == "Missing or invalid bearer token"


@pytest.mark.asyncio
async def test_preview_temp_requires_auth_or_query_token(gateway_app, temp_dir):
    temp_dir.mkdir(parents=True, exist_ok=True)
    (temp_dir / "talk.mp4").write_bytes(b"video-bytes")

    transport = httpx.ASGITransport(app=gateway_app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/preview/temp/talk.mp4")

    assert response.status_code == 401
    assert response.json()["detail"] == "Missing or invalid bearer token"


@pytest.mark.asyncio
async def test_preview_rejects_path_traversal(gateway_app):
    transport = httpx.ASGITransport(app=gateway_app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/preview/result/%2E%2E/secret.mp4?token=test-token")

    assert response.status_code == 400
    assert response.json()["detail"] == "Invalid preview filename"
