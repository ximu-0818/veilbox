import { useState } from 'react'
import { Plus, X } from 'lucide-react'
import type { BoxProfile, Catalogs, GeoMode, TimezoneMode } from '../types'
import { ToggleRow } from './ToggleRow'

interface LocaleFontsTabProps {
  box: BoxProfile
  catalogs: Catalogs | null
  onChange: (next: BoxProfile) => void
}

const SUSPECT_CJK = [
  'yahei',
  'simsun',
  'simhei',
  'kaiti',
  'fangsong',
  'pingfang',
  'dengxian',
  'hiragino',
  'cjk',
  '微软',
  '宋体',
  '黑体',
  '苹方',
]

function isSuspectCjkFont(name: string): boolean {
  const low = name.toLowerCase()
  return SUSPECT_CJK.some((k) => low.includes(k))
}

export function LocaleFontsTab({ box, catalogs, onChange }: LocaleFontsTabProps) {
  const [newFont, setNewFont] = useState('')
  const lf = box.locale_font

  const patchLf = (partial: Partial<typeof lf>) =>
    onChange({ ...box, locale_font: { ...lf, ...partial } })

  const applyFontPreset = (presetKey: string) => {
    const preset = catalogs?.font_presets[presetKey]
    if (!preset) return
    patchLf({
      font_preset: presetKey,
      allowed_fonts: [...preset.fonts],
    })
  }

  const addCustomFont = () => {
    const clean = newFont.trim()
    if (!clean) return
    if (!lf.allowed_fonts.includes(clean)) {
      patchLf({ allowed_fonts: [...lf.allowed_fonts, clean] })
    }
    setNewFont('')
  }

  const removeFont = (font: string) => {
    patchLf({ allowed_fonts: lf.allowed_fonts.filter((f) => f !== font) })
  }

  const isWesternLocale = !lf.primary_locale.toLowerCase().startsWith('zh') &&
    !lf.primary_locale.toLowerCase().startsWith('ja') &&
    !lf.primary_locale.toLowerCase().startsWith('ko')

  return (
    <div className="section-stack">
      {/* Timezone */}
      <section className="section">
        <div className="section-head">
          <h2>时区完全自定义（内核级覆写）</h2>
          <p>覆盖 Intl / Date / Web Worker，支持手动指定任意 IANA 时区或跟随代理出口自动对齐</p>
        </div>

        <div className="grid-2">
          <div className="field">
            <label>时区确定方式</label>
            <select
              value={lf.timezone_mode}
              onChange={(e) => patchLf({ timezone_mode: e.target.value as TimezoneMode })}
            >
              <option value="manual">完全由我手动规定</option>
              <option value="auto_geoip">启动时按代理出口 IP 自动对齐（GeoIP）</option>
            </select>
          </div>
          <div className="field">
            <label>快速选择常用时区</label>
            <select
              disabled={lf.timezone_mode !== 'manual'}
              value={catalogs?.timezones.some((t) => t.tz === lf.timezone) ? lf.timezone : '__custom__'}
              onChange={(e) => {
                if (e.target.value !== '__custom__') {
                  patchLf({ timezone: e.target.value })
                }
              }}
            >
              {catalogs?.timezones.map((t) => (
                <option key={t.tz} value={t.tz}>
                  {t.label} — {t.tz}
                </option>
              ))}
              <option value="__custom__">自定义 IANA 时区标识…</option>
            </select>
          </div>
        </div>

        <div className="field">
          <label>精确 IANA 时区标识（可手填任意合法时区）</label>
          <input
            className="mono"
            disabled={lf.timezone_mode !== 'manual'}
            value={lf.timezone}
            onChange={(e) => patchLf({ timezone: e.target.value })}
            placeholder="America/Los_Angeles / Europe/Berlin / UTC"
          />
        </div>
      </section>

      {/* Language & Geolocation */}
      <section className="section">
        <div className="section-head">
          <h2>系统文字与语言（Locale & Accept-Language）</h2>
          <p>同步改写浏览器语言环境、HTTP Accept-Language 请求头与日期/数字格式</p>
        </div>

        <div className="grid-2">
          <div className="field">
            <label>主系统语言预设</label>
            <select
              value={catalogs?.locales.some((l) => l.code === lf.primary_locale) ? lf.primary_locale : '__custom__'}
              onChange={(e) => {
                const found = catalogs?.locales.find((l) => l.code === e.target.value)
                if (found) {
                  patchLf({ primary_locale: found.code, accept_languages: [...found.accept] })
                }
              }}
            >
              {catalogs?.locales.map((l) => (
                <option key={l.code} value={l.code}>
                  {l.label} ({l.code})
                </option>
              ))}
              <option value="__custom__">自定义 Locale…</option>
            </select>
          </div>
          <div className="field">
            <label>精确主 Locale 代码</label>
            <input
              className="mono"
              value={lf.primary_locale}
              onChange={(e) => patchLf({ primary_locale: e.target.value })}
              placeholder="en-US"
            />
          </div>
        </div>

        <div className="field">
          <label>Accept-Language 优先级列表（英文逗号分隔）</label>
          <input
            className="mono"
            value={lf.accept_languages.join(', ')}
            onChange={(e) =>
              patchLf({
                accept_languages: e.target.value
                  .split(',')
                  .map((s) => s.trim())
                  .filter(Boolean),
              })
            }
            placeholder="en-US, en"
          />
        </div>

        <div className="grid-3">
          <div className="field">
            <label>浏览器地理定位（Geolocation API）</label>
            <select
              value={lf.geo_mode}
              onChange={(e) => patchLf({ geo_mode: e.target.value as GeoMode })}
            >
              <option value="block">彻底拒绝（推荐）</option>
              <option value="manual">手动规定经纬度坐标</option>
              <option value="auto_geoip">跟随代理出口 GeoIP</option>
            </select>
          </div>
          <div className="field">
            <label>纬度 Latitude</label>
            <input
              className="mono"
              type="number"
              step="0.0001"
              disabled={lf.geo_mode !== 'manual'}
              value={lf.latitude ?? ''}
              onChange={(e) => patchLf({ latitude: e.target.value === '' ? null : Number(e.target.value) })}
            />
          </div>
          <div className="field">
            <label>经度 Longitude</label>
            <input
              className="mono"
              type="number"
              step="0.0001"
              disabled={lf.geo_mode !== 'manual'}
              value={lf.longitude ?? ''}
              onChange={(e) => patchLf({ longitude: e.target.value === '' ? null : Number(e.target.value) })}
            />
          </div>
        </div>
      </section>

      {/* System Fonts Isolation */}
      <section className="section">
        <div className="section-head">
          <h2>系统字体白名单隔离（防止宿主机中文字体泄密）</h2>
          <p>内核 C++ 层屏蔽本机字体枚举，只向网站暴露你下方规定的字体白名单</p>
        </div>

        <div className="toggle-list">
          <ToggleRow
            title="严格屏蔽宿主机系统字体（custom_fonts_only）"
            desc="仅向网站开放下方白名单字体，彻底屏蔽本机微软雅黑/宋体/苹方。注：纯英文白名单下，未自带 Web 字体的中文网页将无法渲染汉字（符合真实英文系统特征）。"
            checked={lf.block_host_fonts}
            onChange={(block_host_fonts) => patchLf({ block_host_fonts })}
          />
          <ToggleRow
            title="字体间距微扰防指纹（Font Spacing Seed）"
            desc="绑定箱子独立种子，对字形测量加入确定性亚像素微扰，阻止跨箱子字体指纹追踪。"
            checked={lf.font_spacing_noise}
            onChange={(font_spacing_noise) => patchLf({ font_spacing_noise })}
          />
        </div>

        {lf.block_host_fonts && (
          <>
            <div className="grid-2">
              <div className="field">
                <label>快速套用标准系统字体包</label>
                <select
                  value={lf.font_preset}
                  onChange={(e) => applyFontPreset(e.target.value)}
                >
                  {catalogs &&
                    Object.entries(catalogs.font_presets).map(([key, meta]) => (
                      <option key={key} value={key}>
                        {meta.label} ({meta.fonts.length} 字体)
                      </option>
                    ))}
                </select>
              </div>
              <div className="field">
                <label>手动追加单个允许字体</label>
                <div style={{ display: 'flex', gap: 8 }}>
                  <input
                    className="mono"
                    style={{ flex: 1 }}
                    value={newFont}
                    onChange={(e) => setNewFont(e.target.value)}
                    onKeyDown={(e) => {
                      if (e.key === 'Enter') {
                        e.preventDefault()
                        addCustomFont()
                      }
                    }}
                    placeholder="例如：Inter / Helvetica / Segoe UI"
                  />
                  <button type="button" className="btn" onClick={addCustomFont}>
                    <Plus size={14} /> 添加
                  </button>
                </div>
              </div>
            </div>

            <div>
              <div style={{ fontSize: 12.5, color: 'var(--ink-2)', marginBottom: 6 }}>
                当前白名单字体（共 <span className="mono">{lf.allowed_fonts.length}</span> 个，点击 × 移除）：
              </div>
              <div className="chip-wrap">
                {lf.allowed_fonts.map((font) => {
                  const suspect = isWesternLocale && isSuspectCjkFont(font)
                  return (
                    <span
                      key={font}
                      className={`font-chip ${suspect ? 'suspect' : ''}`}
                      title={suspect ? '警告：西文语言环境下出现中文字体会暴露真实系统' : font}
                    >
                      {font}
                      <button type="button" onClick={() => removeFont(font)} aria-label={`移除 ${font}`}>
                        <X size={12} />
                      </button>
                    </span>
                  )
                })}
                {lf.allowed_fonts.length === 0 && (
                  <span style={{ color: 'var(--muted)', fontSize: 12.5 }}>
                    尚未添加字体，将自动回退到所选字体预设包。
                  </span>
                )}
              </div>
            </div>
          </>
        )}
      </section>
    </div>
  )
}
