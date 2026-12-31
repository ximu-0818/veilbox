<div align="center">

<img src="assets/veilbox.png" alt="VeilBox Icon" width="84" />

# VeilBox

**开源高可定制个人隐私沙箱浏览器与隔离环境控制端**

*零 DNS 泄露代理桥接 · C++ 宿主机字体隔离 · 本机代理智能生成自洽环境 · 内置指纹与泄露审计*

[English](README.md) · [简体中文](README.zh-CN.md)

[![License: MIT](https://img.shields.io/badge/License-MIT-10b981.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.11%20--%203.14-38bdf8.svg)](pyproject.toml)
[![Platform](https://img.shields.io/badge/Platform-Windows%2010%2F11-6366f1.svg)](#快速开始)

</div>

---

## 为什么做 VeilBox？

许多现代网站会从 **DNS 路径、WebRTC 候选地址、宿主机字体枚举、时区偏移、请求头语言与硬件接口** 等维度深度采集浏览器指纹。普通浏览器即使挂了代理，依然存在本地 DNS 泄露、宿主机中文字体暴露、跨站存储关联等问题；而商业“指纹浏览器”大多闭源、黑盒且重运营而非个人隐私。

**VeilBox** 是一款面向个人隐私防护的开源隔离浏览工具，底层基于 **Camoucat / Camoufox C++ 防指纹 Firefox 内核**，搭配自研的 **本地防漏代理桥接器**，做到 100% 透明、零黑盒、高可定制。

---

## 核心能力

- **零 DNS 泄露 + 断网保护（Kill Switch）**
  - 每个运行中的环境都会拉起独立的本地 `127.0.0.1` 双协议（**SOCKS5 + HTTP CONNECT**）防漏桥接器（`backend/proxy_bridge.py`）。
  - 强制远程 DNS 解析（`network.proxy.socks_remote_dns = true`）、关闭 DoH 绕过（`network.trr.mode = 5`）、禁用 DNS 预取与投机连接，透传原始域名至上游代理，本机不做目标域名解析。
  - 原生支持带用户名/密码认证的 `SOCKS5` / `HTTP` / `HTTPS` 代理，浏览器零认证弹窗。
  - **Kill Switch**：上游代理不可达时强制拒绝联网，绝不静默回退本机直连。
  - **本地回环防端口扫描**：阻断网页探测本机 `127.0.0.1` 其他敏感端口（仅白名单放行 VeilBox 自身本地门户端口）。
- **C++ 层宿主机字体隔离与语言/时区控制**
  - 在 Gecko 内核层开启 `custom_fonts_only`，彻底隔离宿主机中文字体（微软雅黑、宋体、黑体、苹方等），只暴露白名单标准字体。
  - 自由规定任意 IANA 时区、`navigator.language`、HTTP `Accept-Language` 与地理定位策略。
- **本机代理自动探测 + 一键智能生成自洽环境**
  - 自动扫描本机常见代理端口（Clash `7890`/`7897`、v2rayN `10808`/`10809`、Sing-box `2080`、SS `1080`），安全探测出口 IP 与地区，自动推导出 **A+ 满分自洽环境**（精确对齐出口时区、匹配语言与无中文字体白名单、城市级坐标、WebRTC & 三重 DNS 锁）。
- **启动前环境自洽与泄露体检仪**
  - 实时进行 `0–100`（`A+` ~ `D`）评级，自动揪出代理出口与时区冲突、西文环境混入中文字体、目标系统与字体包不匹配、DNS/WebRTC 防护缺失等问题。
- **专属深色浏览器皮肤、隐私搜索门户与临时会话**
  - 自动注入极简深色 `userChrome.css` 并精简原版杂项，地址栏左侧常驻纯 ASCII 环境状态徽章。
  - 启动直达内置 **Private Search 隐私搜索页**（DuckDuckGo / Startpage / Brave / Google / Bing），顶部实时展示时区、WebRTC、中文字体隔离状态，支持一键切换环境、重置会话与查看完整指纹审计报告。
  - 支持 **临时隔离会话（Ephemeral）**：关闭窗口瞬间物理销毁全部 Cookie、缓存与本地存储。
- **极客级 100% 透明与可定制**
  - 内置 **Raw Camoucat Config JSON** 与 **Raw Firefox `about:config` JSON** 编辑器，并提供完整的最终编译配置预览。

---

## 系统架构

```mermaid
flowchart LR
    UI["VeilBox 桌面端\n(WebView2 + React)"] -->|REST API| API["FastAPI 控制引擎\n(体检仪 · 智能推导 · 加固编译)"]
    API -->|单环境独立桥接| Bridge["本地 SOCKS5 / HTTP 桥接器\n(零本地 DNS · Kill Switch · 回环防扫描)"]
    Bridge -->|原始域名隧道| Upstream["用户指定的上游代理\n(SOCKS5 / HTTP / HTTPS + 认证)"]
    API -->|拉起隔离 Profile| Kernel["Camoucat C++ 隐私内核\n(custom_fonts_only · 时区 · WebRTC · 皮肤)"]
    Kernel -->|全部流量强制经 127.0.0.1| Bridge
```

---

## 快速开始

### 方式一：直接下载 Windows 独立客户端（`VeilBox.exe`）

1. 前往 [GitHub Releases](../../releases) 下载最新的 `VeilBox-win64.zip`。
2. 解压后双击运行 **`VeilBox.exe`**（便携模式，数据保存在同级 `VeilBoxData/`）。
3. 首次在新电脑运行时，点击顶栏 **「一键安装内核」** 自动下载 Camoucat 隐私浏览器内核。
4. 点击 **「自动生成并启动」** 或选择任意预设环境即可开始安全浏览。

### 方式二：从源码运行

```powershell
git clone https://github.com/ximu-0818/veilbox.git
cd veilbox

# 1. 创建虚拟环境并安装 Python 依赖
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# 2. 下载 Camoucat 隐私内核与 GeoIP 数据库
.\.venv\Scripts\camoucat.exe fetch

# 3. 构建前端静态资源
cd frontend
npm install
npm run build
cd ..

# 4. 启动桌面窗口或 Web 控制台
.\.venv\Scripts\python.exe desktop_app.py
# 或使用 Web 控制台模式：
.\.venv\Scripts\python.exe run.py
```

### 方式三：本地打包独立 `VeilBox.exe`

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-build.txt
powershell -ExecutionPolicy Bypass -File .\build_exe.ps1
# 构建成品位于：dist\VeilBox\VeilBox.exe
```

---

## 单元测试

```powershell
.\.venv\Scripts\pytest.exe -v
```

---

## 合规与安全边界说明

VeilBox 致力于**个人隐私防护、反跨站追踪与浏览器环境隔离**：
- 不提供任何绕过验证码（CAPTCHA）或人机挑战的功能；
- 严格屏蔽宿主机中文字体（`custom_fonts_only`）时，纯英文白名单环境无法渲染未自带 Web 字体的中文网页，这属于真实非中文系统的正常特征；
- 威胁模型与漏洞披露流程请查阅 [SECURITY.md](SECURITY.md)。

---

## 开源协议

基于 [MIT License](LICENSE) 开源发布。底层隐私内核感谢开源项目 [Camoucat / Camoufox](https://github.com/daijro/camoucat)。
