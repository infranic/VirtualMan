#!/usr/bin/env node
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const skillName = "create-digital-human-video";
const extensionName = "virtualman-skill";
const packageRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const skillSource = path.join(packageRoot, "skills", skillName);
const geminiSource = path.join(packageRoot, "extensions", "gemini", extensionName);

const help = `VirtualMan skill installer

Usage:
  npx -y @infranic-org/virtualman-skill install [codex|claude|gemini|all] [options]

Examples:
  npx -y @infranic-org/virtualman-skill install codex
  npx -y @infranic-org/virtualman-skill install claude
  npx -y @infranic-org/virtualman-skill install gemini
  npx -y @infranic-org/virtualman-skill install all

Options:
  --replace      Move an existing target aside before installing.
  --copy         Copy files. This is the default and safest mode for npx.
  --link         Symlink files from this package cache instead of copying.
  -h, --help     Show this help.

Environment overrides:
  CODEX_SKILLS_DIR   Codex skills directory. Default: ~/.agents/skills
  CLAUDE_SKILLS_DIR  Claude Code skills directory. Default: ~/.claude/skills
  GEMINI_EXT_DIR     Gemini CLI extensions directory. Default: ~/.gemini/extensions
`;

function main() {
  const args = process.argv.slice(2);
  if (args.includes("-h") || args.includes("--help")) {
    console.log(help);
    return;
  }

  const command = args.shift() ?? "install";
  if (command !== "install") {
    fail(`Unknown command: ${command}`);
  }

  let targetHost = "codex";
  if (args[0] && !args[0].startsWith("-")) {
    targetHost = args.shift();
  }

  let replace = false;
  let mode = "copy";
  for (const arg of args) {
    if (arg === "--replace") {
      replace = true;
    } else if (arg === "--copy") {
      mode = "copy";
    } else if (arg === "--link") {
      mode = "link";
    } else {
      fail(`Unknown option: ${arg}`);
    }
  }

  if (!fs.existsSync(path.join(skillSource, "SKILL.md"))) {
    fail(`Skill source not found: ${skillSource}`);
  }

  const hosts = expandHosts(targetHost);
  for (const host of hosts) {
    installHost(host, { replace, mode });
  }

  console.log("");
  console.log("Done. Restart the target CLI/app if the new skill or extension is not visible yet.");
}

function expandHosts(host) {
  if (host === "all") return ["codex", "claude", "gemini"];
  if (["codex", "claude", "gemini"].includes(host)) return [host];
  fail(`Unknown install target: ${host}`);
}

function installHost(host, options) {
  if (host === "codex") {
    const skillsDir = process.env.CODEX_SKILLS_DIR || path.join(os.homedir(), ".agents", "skills");
    installTree(skillSource, path.join(skillsDir, skillName), options);
    console.log(`Codex: installed ${skillName}`);
    console.log(`  Invoke with: $${skillName}`);
    return;
  }

  if (host === "claude") {
    const skillsDir = process.env.CLAUDE_SKILLS_DIR || path.join(os.homedir(), ".claude", "skills");
    installTree(skillSource, path.join(skillsDir, skillName), options);
    console.log(`Claude Code: installed ${skillName}`);
    console.log(`  Invoke with: /${skillName}`);
    return;
  }

  if (host === "gemini") {
    if (options.mode === "link") {
      fail("Gemini installation uses copy mode because the extension needs a generated bundled skill directory.");
    }
    const extensionsDir = process.env.GEMINI_EXT_DIR || path.join(os.homedir(), ".gemini", "extensions");
    const target = path.join(extensionsDir, extensionName);
    installTree(geminiSource, target, options);
    copyTree(skillSource, path.join(target, "skill"), { replace: true });
    console.log(`Gemini CLI: installed ${extensionName}`);
    console.log("  Restart Gemini CLI, then ask it to create a VirtualMan digital-human video.");
  }
}

function installTree(source, target, { replace, mode }) {
  if (isSameSymlink(target, source)) {
    console.log(`Already installed: ${target} -> ${source}`);
    return;
  }

  if (existsAny(target)) {
    if (!replace) {
      fail(`Target already exists: ${target}\nRun again with --replace to move it aside first.`);
    }
    const backup = `${target}.backup.${timestamp()}`;
    fs.renameSync(target, backup);
    console.log(`Moved existing target to: ${backup}`);
  }

  fs.mkdirSync(path.dirname(target), { recursive: true });
  if (mode === "link") {
    fs.symlinkSync(source, target, "dir");
    console.log(`Linked: ${target} -> ${source}`);
  } else {
    copyTree(source, target, { replace: false });
    console.log(`Copied: ${target}`);
  }
}

function copyTree(source, target, { replace }) {
  if (existsAny(target)) {
    if (!replace) {
      fail(`Target already exists: ${target}`);
    }
    fs.rmSync(target, { recursive: true, force: true });
  }
  fs.mkdirSync(path.dirname(target), { recursive: true });
  fs.cpSync(source, target, { recursive: true, verbatimSymlinks: true });
}

function isSameSymlink(target, source) {
  try {
    const stat = fs.lstatSync(target);
    if (!stat.isSymbolicLink()) return false;
    const linkedTo = fs.readlinkSync(target);
    const resolvedLink = path.resolve(path.dirname(target), linkedTo);
    return resolvedLink === source;
  } catch {
    return false;
  }
}

function existsAny(target) {
  try {
    fs.lstatSync(target);
    return true;
  } catch (error) {
    if (error?.code === "ENOENT") return false;
    throw error;
  }
}

function timestamp() {
  const now = new Date();
  const pad = (value) => String(value).padStart(2, "0");
  return [
    now.getFullYear(),
    pad(now.getMonth() + 1),
    pad(now.getDate()),
    pad(now.getHours()),
    pad(now.getMinutes()),
    pad(now.getSeconds())
  ].join("");
}

function fail(message) {
  console.error(message);
  console.error("");
  console.error(help.trimEnd());
  process.exit(1);
}

main();
