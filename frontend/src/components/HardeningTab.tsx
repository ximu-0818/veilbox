import { useEffect, useState } from 'react'
import { Code2, Eye, RefreshCw } from 'lucide-react'
import { api } from '../api'
import type { BoxProfile, ReferrerPolicy } from '../types'
import { ToggleRow } from './ToggleRow'

interface HardeningTabProps {
  box: BoxProfile
  onChange: (next: BoxProfile) => void
}

export function HardeningTab({ box, onChange }: HardeningTabProps) {
  const h = box.hardening
  const [camouText, setCamouText] = useState(() =>
    JSON.stringify(h.custom_camoufox_config, null, 2),
  )
  const [prefsText, setPrefsText] = useState(() =>
    JSON.stringify(h.custom_firefox_prefs, null, 2),
  )
  const [camouErr, setCamouErr] = useState('')
  const [prefsErr, setPrefsErr] = useState('')
  const [compiled, setCompiled] = useState<Record<string, unknown> | null>(null)
  const [loadingPreview, setLoadingPreview] = useState(false)

  useEffect(() => {
    setCamouText(JSON.stringify(box.hardening.custom_camoufox_config, null, 2))
    setPrefsText(JSON.stringify(box.hardening.custom_firefox_prefs, null, 2))
    setCamouErr('')
    setPrefsErr('')
    setCompiled(null)
  }, [box.id])

  const patchH = (partial: Partial<typeof h>) =>
    onChange({ ...box, hardening: { ...h, ...partial } })

  const handleCamouEdit = (raw: string) => {
    setCamouText(raw)
    try {
      const parsed = raw.trim() ? JSON.parse(raw) : {}
      if (typeof parsed !== 'object' || Array.isArray(parsed) || parsed === null) {
        setCamouErr('必须是 JSON 对象（{ "key": value }）')
        return
      }
      setCamouErr('')
      patchH({ custom_camoufox_config: parsed })
    } catch (e) {
      setCamouErr(e instanceof Error ? e.message : 'JSON 语法错误')
    }
  }

  const handlePrefsEdit = (raw: string) => {
    setPrefsText(raw)
    try {
      const parsed = raw.trim() ? JSON.parse(raw) : {}
      if (typeof parsed !== 'object' || Array.isArray(parsed) || parsed === null) {
        setPrefsErr('必须是 JSON 对象（{ "pref.name": value }）')
        return
      }
      setPrefsErr('')
      patchH({ custom_firefox_prefs: parsed })
    } catch (e) {
      setPrefsErr(e instanceof Error ? e.message : 'JSON 语法错误')
    }
  }

  const loadPreview = async () => {
    setLoadingPreview(true)
    try {
      const data = await api.getCompiledConfig(box.id)
      setCompiled(data)
    } finally {
      setLoadingPreview(false)
    }
  }

  return (
    <div className="section-stack">
      <section className="section">
        <div className="section-head">
          <h2>内核级隐私加固开关</h2>
          <p>默认面向强隐私防护预设，可按目标站点兼容性逐项微调</p>
        </div>

        <div className="toggle-list">
          <ToggleRow
            title="Total Cookie Protection（dFPI 跨站状态分区）"
            desc="将 Cookie、LocalStorage、Cache 按顶级站点隔离，第三方追踪器无法跨站关联身份。"
            checked={h.total_cookie_protection}
            onChange={(total_cookie_protection) => patchH({ total_cookie_protection })}
          />
          <ToggleRow
            title="严格内容拦截 + 追踪参数清洗 + GPC 信号"
            desc="开启严格反追踪、自动剔除 URL 追踪参数（utm/fbclid 等），并发送 Global Privacy Control。"
            checked={h.strict_tracking_protection}
            onChange={(strict_tracking_protection) => patchH({ strict_tracking_protection })}
          />
          <ToggleRow
            title="强制 HTTPS-Only 模式"
            desc="拒绝明文 HTTP 降级传输，防止中间人劫持与嗅探。"
            checked={h.https_only_mode}
            onChange={(https_only_mode) => patchH({ https_only_mode })}
          />
          <ToggleRow
            title="全量封杀浏览器遥测、崩溃上报与连通性探测"
            desc="关闭 Telemetry、Health Report、Normandy 实验与 Captive Portal 自动外连。"
            checked={h.kill_telemetry}
            onChange={(kill_telemetry) => patchH({ kill_telemetry })}
          />
          <ToggleRow
            title="阻断 navigator.sendBeacon 后台静默回传"
            desc="防止网页在关闭标签页瞬间偷偷发送行为统计与埋点数据。"
            checked={h.block_beacon_api}
            onChange={(block_beacon_api) => patchH({ block_beacon_api })}
          />
          <ToggleRow
            title="禁用电池（Battery）、手柄（Gamepad）与运动传感器 API"
            desc="消除常见的侧信道硬件指纹探测接口。"
            checked={h.disable_battery_api && h.disable_gamepad_api && h.disable_sensors}
            onChange={(v) =>
              patchH({
                disable_battery_api: v,
                disable_gamepad_api: v,
                disable_sensors: v,
              })
            }
          />
          <ToggleRow
            title="禁用表单自动填充与密码管理器"
            desc="防止隐藏输入框窃取自动填充信息，不在沙箱内留存明文凭证。"
            checked={h.disable_autofill}
            onChange={(disable_autofill) => patchH({ disable_autofill })}
          />
          <ToggleRow
            title="关闭剪贴板监听事件（Clipboard Events）"
            desc="阻止网页静默监听你的复制/粘贴行为（注意：极少数富文本编辑器可能受影响）。"
            checked={h.disable_clipboard_events}
            onChange={(disable_clipboard_events) => patchH({ disable_clipboard_events })}
          />
          <ToggleRow
            title="禁用 Service Workers（阻断后台常驻脚本）"
            desc="彻底杜绝站点后台驻留缓存与离线追踪（注意：部分 PWA 应用依赖它）。"
            checked={h.disable_service_workers}
            onChange={(disable_service_workers) => patchH({ disable_service_workers })}
          />
          <ToggleRow
            title="退出时自动清空缓存与离线存储"
            desc="关闭箱子时清理缓存文件；若为持久箱子则仍保留登录态 Cookie。"
            checked={h.clear_cache_on_exit}
            onChange={(clear_cache_on_exit) => patchH({ clear_cache_on_exit })}
          />
          <ToggleRow
            title="启用 Letterboxing 窗口尺寸标准化留白"
            desc="类似 Tor Browser，用边缘留白将可视区域对齐到标准网格尺寸，消除窗口大小指纹。"
            checked={h.resist_fingerprinting_extras}
            onChange={(resist_fingerprinting_extras) => patchH({ resist_fingerprinting_extras })}
          />
        </div>

        <div className="grid-2">
          <div className="field">
            <label>跨站 Referrer 来源头策略</label>
            <select
              value={h.referrer_policy}
              onChange={(e) => patchH({ referrer_policy: e.target.value as ReferrerPolicy })}
            >
              <option value="strict_origin">仅发送源域名（兼顾隐私与兼容，推荐）</option>
              <option value="same_origin">仅同源发送，跨站完全隐藏</option>
              <option value="no_referrer">完全不发送 Referrer（最严格）</option>
            </select>
          </div>
        </div>
      </section>

      {/* Power-User Raw Overrides */}
      <section className="section">
        <div className="section-head">
          <h2>
            <Code2 size={15} style={{ verticalAlign: 'middle', marginRight: 6 }} />
            极客底层覆写（100% 开放，无黑盒限制）
          </h2>
          <p>直接注入任意 Camoucat C++ 指纹属性与 Firefox about:config 键值（最高优先级）</p>
        </div>

        <div className="grid-2">
          <div className="field">
            <label>Raw Camoucat / Camoufox Config (JSON)</label>
            <textarea
              className="code-editor"
              spellCheck={false}
              value={camouText}
              onChange={(e) => handleCamouEdit(e.target.value)}
            />
            {camouErr ? (
              <span className="field-hint" style={{ color: '#fca5a5' }}>
                {camouErr}
              </span>
            ) : (
              <span className="field-hint">
                示例：<code>{'{"navigator.maxTouchPoints": 0}'}</code>
              </span>
            )}
          </div>

          <div className="field">
            <label>Raw Firefox user_prefs / about:config (JSON)</label>
            <textarea
              className="code-editor"
              spellCheck={false}
              value={prefsText}
              onChange={(e) => handlePrefsEdit(e.target.value)}
            />
            {prefsErr ? (
              <span className="field-hint" style={{ color: '#fca5a5' }}>
                {prefsErr}
              </span>
            ) : (
              <span className="field-hint">
                示例：<code>{'{"dom.webnotifications.enabled": false}'}</code>
              </span>
            )}
          </div>
        </div>
      </section>

      {/* Transparent Compiled Preview */}
      <section className="section">
        <div className="section-head">
          <h2>最终编译参数透明审计</h2>
          <p>查看保存后实际下发给 Camoucat 与 Firefox 的完整配置快照</p>
        </div>

        <div>
          <button type="button" className="btn" onClick={loadPreview} disabled={loadingPreview}>
            {loadingPreview ? <RefreshCw size={14} /> : <Eye size={14} />}
            查看当前已保存配置的完整编译结果
          </button>
        </div>

        {compiled && <pre className="code-preview">{JSON.stringify(compiled, null, 2)}</pre>}
      </section>
    </div>
  )
}
