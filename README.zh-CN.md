<p align="center">
  <img src="website/assets/virtualman-logo-source.png" alt="VirtualMan logo" width="144">
</p>

<h1 align="center">VirtualMan</h1>

<p align="center">
  一个免费、高质量、可插拔的开源数字人解决方案。
</p>

<p align="center">
  <a href="README.md">English</a> | <a href="README.zh-CN.md">简体中文</a>
</p>

项目官网：[中文](https://infranic.github.io/VirtualMan/) |
[English](https://infranic.github.io/VirtualMan/en.html)

VirtualMan 用于从参考视频和文案或音频生成高质量数字人口播视频。项目提供
Agent Skill、稳定的 Provider HTTP 契约、任务记录，以及默认的 Duix 兼容
gateway。Codex、Claude、Gemini 等 Agent 环境可以接入同一套生成流程，也可以
替换为兼容契约的数字人后端。

> 默认后端基于 DUIX.COM 构建，使用 Duix.Avatar 作为可选运行时。该运行时遵循
> DUIX.COM Community License，和本仓库 Apache-2.0 许可相互独立。详情请阅读
> [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。

## 架构

```mermaid
flowchart LR
  Input["脚本与素材"] --> Skill["Agent Skill"]
  Skill --> Contract["Provider HTTP 契约"]
  Contract --> Gateway["duix-gateway"]
  Gateway --> Backend["TTS / ASR / Duix.Avatar"]
  Backend --> Result["生成视频"]
  Result --> Validate["技术校验"]
  Validate --> Manifest["Manifest 记录"]
```

- `skills/create-digital-human-video`：Agent 工作流、客户端脚本、结果校验和示例配置。
- `services/duix-gateway`：带鉴权的 FastAPI gateway，以及默认 Provider 的 Docker Compose 部署。
- `contracts`：稳定的 Provider OpenAPI 契约。

## 安装 Agent Skill

通过 `npx` 直接安装：

```bash
npx -y @infranic-org/virtualman-skill install codex
```

npm 安装器也支持其他 Agent CLI：

```bash
npx -y @infranic-org/virtualman-skill install claude
npx -y @infranic-org/virtualman-skill install gemini
npx -y @infranic-org/virtualman-skill install all
```

Codex 和 Claude 会获得完整的 `SKILL.md` 技能目录。Gemini 会获得 Gemini CLI
extension wrapper，以及同一套工作流文件。`npx` 安装器会把文件复制到目标
Agent 目录，不需要先克隆本仓库。

如果已经克隆了仓库，也可以本地安装 Codex 目标：

```bash
make install-skill
```

该命令会在 `${CODEX_SKILLS_DIR:-$HOME/.agents/skills}` 下创建符号链接。如需
复制文件而不是符号链接，请运行 `make install-skill-copy`。

Codex 目标安装后，如果 Codex 已经在运行，请重启后再使用
`$create-digital-human-video` 调用 Skill。

## 部署默认后端

建议环境：Linux 或 WSL、NVIDIA GPU 和驱动、Docker、Docker Compose、NVIDIA
Container Toolkit、FFmpeg，以及足够的模型镜像存储空间。

```bash
cd services/duix-gateway
cp .env.example .env
# 修改 GATEWAY_TOKEN，并根据本机情况调整已占用端口。
./scripts/gpu-check.sh
./scripts/start.sh
./scripts/smoke-test.sh
```

`start.sh` 会在拉取镜像或启动服务前检查端口占用，不会终止已有进程。底层模型
服务端口默认只绑定到 localhost；带鉴权的 gateway 默认使用 `8787` 端口。

配置 Skill 客户端：

```bash
export DUIX_GATEWAY_URL=http://127.0.0.1:8787
export DUIX_GATEWAY_TOKEN=your-token
```

从文本生成视频：

```bash
python3 skills/create-digital-human-video/scripts/render.py \
  --video reference.mp4 \
  --text "你好，这是一次数字人口播测试。" \
  --output output/talking-head.mp4
```

命令会等待任务完成，下载结果，执行媒体技术校验，并在视频旁自动保存一份
manifest 任务记录。普通使用者只需要关注 MP4；这份记录主要用于排查和追溯。也可以
单独运行校验器：

```bash
python3 skills/create-digital-human-video/scripts/validate_output.py \
  output/talking-head.mp4
```

## 开发

```bash
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -r requirements-dev.txt
make check
```

模型权重、生成媒体、token 和运行时数据都不应写入 Git。gateway 默认开启结果访问
鉴权（`PUBLIC_RESULTS=false`）。请只使用你有权使用的人脸和声音素材，并在观众
可能误认为是真实影像的场景中明确说明合成属性。

## License

本仓库中的原创代码和文档使用 Apache License 2.0。第三方服务、镜像和模型保留其
各自条款。
