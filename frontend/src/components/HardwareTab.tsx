import type { BoxProfile, TargetOS } from '../types'
import { ToggleRow } from './ToggleRow'

interface HardwareTabProps {
  box: BoxProfile
  onChange: (next: BoxProfile) => void
}

const SCREEN_PRESETS = [
  { label: '1920 × 1080 (主流桌面 FHD)', sw: 1920, sh: 1080, vw: 1440, vh: 900, dpr: 1 },
  { label: '2560 × 1440 (2K 显示器)', sw: 2560, sh: 1440, vw: 1600, vh: 960, dpr: 1 },
  { label: '2560 × 1600 (MacBook Pro Retina)', sw: 2560, sh: 1600, vw: 1440, vh: 900, dpr: 2 },
  { label: '1536 × 864 (Windows 125% 缩放)', sw: 1536, sh: 864, vw: 1366, vh: 768, dpr: 1.25 },
  { label: '1366 × 768 (轻薄本常见分辨率)', sw: 1366, sh: 768, vw: 1280, vh: 720, dpr: 1 },
]

export function HardwareTab({ box, onChange }: HardwareTabProps) {
  const hw = box.hardware
  const patchHw = (partial: Partial<typeof hw>) =>
    onChange({ ...box, hardware: { ...hw, ...partial } })

  return (
    <div className="section-stack">
      <section className="section">
        <div className="section-head">
          <h2>伪装操作系统与屏幕规格</h2>
          <p>Camoucat 内核自动对齐对应操作系统的 User-Agent、平台标识与窗口特征</p>
        </div>

        <div className="grid-2">
          <div className="field">
            <label>目标操作系统</label>
            <select
              value={hw.target_os}
              onChange={(e) => patchHw({ target_os: e.target.value as TargetOS })}
            >
              <option value="windows">Windows (主流桌面伪装)</option>
              <option value="macos">macOS (Apple 桌面伪装)</option>
              <option value="linux">Linux (Ubuntu / Debian 桌面伪装)</option>
            </select>
          </div>
          <div className="field">
            <label>快速套用常见分辨率预设</label>
            <select
              value=""
              onChange={(e) => {
                const idx = Number(e.target.value)
                const item = SCREEN_PRESETS[idx]
                if (item) {
                  patchHw({
                    screen_width: item.sw,
                    screen_height: item.sh,
                    viewport_width: item.vw,
                    viewport_height: item.vh,
                    device_pixel_ratio: item.dpr,
                  })
                }
              }}
            >
              <option value="">选择常用显示器规格…</option>
              {SCREEN_PRESETS.map((p, i) => (
                <option key={p.label} value={i}>
                  {p.label}
                </option>
              ))}
            </select>
          </div>
        </div>

        <div className="grid-3">
          <div className="field">
            <label>屏幕宽度 (px)</label>
            <input
              className="mono"
              type="number"
              value={hw.screen_width}
              onChange={(e) => patchHw({ screen_width: Number(e.target.value) || 1920 })}
            />
          </div>
          <div className="field">
            <label>屏幕高度 (px)</label>
            <input
              className="mono"
              type="number"
              value={hw.screen_height}
              onChange={(e) => patchHw({ screen_height: Number(e.target.value) || 1080 })}
            />
          </div>
          <div className="field">
            <label>像素缩放比 (DPR)</label>
            <select
              className="mono"
              value={hw.device_pixel_ratio}
              onChange={(e) => patchHw({ device_pixel_ratio: Number(e.target.value) })}
            >
              <option value={1}>1.0</option>
              <option value={1.25}>1.25</option>
              <option value={1.5}>1.5</option>
              <option value={2}>2.0 (Retina)</option>
            </select>
          </div>
        </div>

        <div className="grid-2">
          <div className="field">
            <label>窗口视口宽度 (px)</label>
            <input
              className="mono"
              type="number"
              value={hw.viewport_width}
              onChange={(e) => patchHw({ viewport_width: Number(e.target.value) || 1440 })}
            />
          </div>
          <div className="field">
            <label>窗口视口高度 (px)</label>
            <input
              className="mono"
              type="number"
              value={hw.viewport_height}
              onChange={(e) => patchHw({ viewport_height: Number(e.target.value) || 900 })}
            />
          </div>
        </div>
      </section>

      <section className="section">
        <div className="section-head">
          <h2>CPU、内存与图形/渲染指纹防护</h2>
          <p>自定义硬件并发指标与 WebGL 显卡特征，留空则由内核按目标 OS 生成高真实度组合</p>
        </div>

        <div className="grid-2">
          <div className="field">
            <label>CPU 逻辑核心数（hardwareConcurrency）</label>
            <select
              className="mono"
              value={hw.hardware_concurrency}
              onChange={(e) => patchHw({ hardware_concurrency: Number(e.target.value) })}
            >
              {[2, 4, 6, 8, 12, 16].map((n) => (
                <option key={n} value={n}>
                  {n} Cores
                </option>
              ))}
            </select>
          </div>
          <div className="field">
            <label>宣称设备内存（GB）</label>
            <select
              className="mono"
              value={hw.device_memory}
              onChange={(e) => patchHw({ device_memory: Number(e.target.value) })}
            >
              {[4, 8, 16, 32].map((n) => (
                <option key={n} value={n}>
                  {n} GB
                </option>
              ))}
            </select>
          </div>
        </div>

        <div className="grid-2">
          <div className="field">
            <label>自定义 WebGL Vendor（选填，留空自动匹配 OS）</label>
            <input
              className="mono"
              disabled={!hw.webgl_enabled}
              value={hw.webgl_vendor}
              onChange={(e) => patchHw({ webgl_vendor: e.target.value })}
              placeholder="例如：Google Inc. (Intel)"
            />
          </div>
          <div className="field">
            <label>自定义 WebGL Renderer（选填，留空自动匹配 OS）</label>
            <input
              className="mono"
              disabled={!hw.webgl_enabled}
              value={hw.webgl_renderer}
              onChange={(e) => patchHw({ webgl_renderer: e.target.value })}
              placeholder="例如：ANGLE (Intel, Intel(R) UHD Graphics Direct3D11)"
            />
          </div>
        </div>

        <div className="toggle-list">
          <ToggleRow
            title="启用 WebGL（并由内核做指纹伪装）"
            desc="关闭可彻底阻断 WebGL 指纹，但部分现代网页/地图/图表可能降级或触发额外校验。"
            checked={hw.webgl_enabled}
            onChange={(webgl_enabled) => patchHw({ webgl_enabled })}
          />
          <ToggleRow
            title="Canvas 底层抗指纹扰动（canvas_noise）"
            desc="在 C++ 渲染层对 Canvas 导出像素做轻微抗追踪保护，防止跨站 Canvas 哈希追踪。"
            checked={hw.canvas_anti_fp}
            onChange={(canvas_anti_fp) => patchHw({ canvas_anti_fp })}
          />
          <ToggleRow
            title="AudioContext 音频指纹防护"
            desc="保护音频上下文特征不被网站用于唯一设备标识。"
            checked={hw.audio_anti_fp}
            onChange={(audio_anti_fp) => patchHw({ audio_anti_fp })}
          />
        </div>
      </section>
    </div>
  )
}
