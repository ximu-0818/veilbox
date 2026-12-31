import {
  AlertTriangle,
  CheckCircle2,
  Flame,
  RefreshCw,
  ShieldAlert,
  ShieldCheck,
  Terminal,
} from 'lucide-react'
import type { AuditReport, BoxProfile, RuntimeStatus } from '../types'
import { ToggleRow } from './ToggleRow'

interface AuditTabProps {
  box: BoxProfile
  audit: AuditReport
  runtime: RuntimeStatus
  diskBytes: number
  onChange: (next: BoxProfile) => void
  onRegenSeed: () => void
}

function formatBytes(n: number): string {
  if (n < 1024) return `${n} B`
  if (n < 1024 * 1024) return `${(n / 1024).toFixed(1)} KB`
  return `${(n / (1024 * 1024)).toFixed(1)} MB`
}

export function AuditTab({
  box,
  audit,
  runtime,
  diskBytes,
  onChange,
  onRegenSeed,
}: AuditTabProps) {
  const gradeCls =
    audit.grade === 'A+' || audit.grade === 'A'
      ? 'g-a'
      : audit.grade === 'B'
        ? 'g-b'
        : 'g-c'

  return (
    <div className="section-stack">
      {/* Live Runtime Telemetry if running */}
      {runtime.running && (
        <section className="section">
          <div className="section-head">
            <h2>运行中沙箱实时遥测</h2>
            <p className="mono">127.0.0.1:{runtime.bridge_port ?? 'DIRECT'}</p>
          </div>
          <div className="proxy-result ok">
            <div className="kv-grid">
              <div className="kv-item">
                <span className="kv-k">状态</span>
                <span className="kv-v" style={{ color: '#6ee7b7' }}>
                  RUNNING {runtime.ephemeral ? '(阅后即焚)' : '(持久隔离)'}
                </span>
              </div>
              <div className="kv-item">
                <span className="kv-k">本地防漏桥接端口</span>
                <span className="kv-v">
                  {runtime.bridge_port ? `SOCKS5 127.0.0.1:${runtime.bridge_port}` : '直连模式'}
                </span>
              </div>
              <div className="kv-item">
                <span className="kv-k">已安全隧道转发连接</span>
                <span className="kv-v">{runtime.proxied_connections}</span>
              </div>
              <div className="kv-item">
                <span className="kv-k">已拦截异常/泄露连接</span>
                <span className="kv-v" style={{ color: runtime.blocked_connections > 0 ? '#fcd34d' : undefined }}>
                  {runtime.blocked_connections}
                </span>
              </div>
            </div>
            {runtime.last_error && (
              <div style={{ fontSize: 12, color: '#fca5a5' }} className="mono">
                <Terminal size={13} style={{ verticalAlign: 'middle', marginRight: 6 }} />
                最近拦截/错误：{runtime.last_error}
              </div>
            )}
          </div>
        </section>
      )}

      {/* Consistency & Leak Auditor */}
      <section className="section">
        <div className="section-head">
          <h2>环境自洽与隐私泄露体检</h2>
          <p>启动前实时检测 IP / 时区 / 语言 / 字体 / DNS / WebRTC 矛盾与风险</p>
        </div>

        <div className="audit-strip">
          <div style={{ display: 'flex', alignItems: 'center', gap: 14 }}>
            <span className={`grade ${gradeCls}`} style={{ fontSize: 18, padding: '6px 12px' }}>
              {audit.grade}
            </span>
            <div>
              <div style={{ fontWeight: 600, fontSize: 15 }}>
                综合隐蔽与防护评分：<span className="mono">{audit.score} / 100</span>
              </div>
              <div style={{ fontSize: 12.5, color: 'var(--muted)' }}>
                高危泄露 {audit.critical_count} 项 · 提醒 {audit.warning_count} 项 · 已通过 {audit.pass_count} 项
              </div>
            </div>
          </div>
          <div className="mono" style={{ fontSize: 12, color: 'var(--muted)' }}>
            配置目录占用：{box.ephemeral ? '阅后即焚（内存/临时目录）' : formatBytes(diskBytes)}
          </div>
        </div>

        <div className="finding-list">
          {audit.findings.map((f) => (
            <div key={f.id} className={`finding ${f.severity}`}>
              {f.severity === 'critical' ? (
                <ShieldAlert size={18} color="#ef4444" style={{ flexShrink: 0, marginTop: 2 }} />
              ) : f.severity === 'warning' ? (
                <AlertTriangle size={18} color="#f59e0b" style={{ flexShrink: 0, marginTop: 2 }} />
              ) : (
                <CheckCircle2 size={18} color="#10b981" style={{ flexShrink: 0, marginTop: 2 }} />
              )}
              <div style={{ flex: 1 }}>
                <div className="finding-title">{f.title}</div>
                <div className="finding-detail">{f.detail}</div>
                {f.suggestion && <div className="finding-fix">修复建议：{f.suggestion}</div>}
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* Box Identity & Lifecycle */}
      <section className="section">
        <div className="section-head">
          <h2>箱子生命周期与身份配置</h2>
          <p>控制存储隔离策略、启动首页与指纹随机种子</p>
        </div>

        <div className="toggle-list">
          <ToggleRow
            title="阅后即焚模式（Ephemeral Sandbox）"
            desc="每次启动创建全新临时沙箱目录，关闭浏览器窗口瞬间彻底物理删除 Cookie、缓存与本地存储。"
            checked={box.ephemeral}
            onChange={(ephemeral) => onChange({ ...box, ephemeral })}
          />
        </div>

        <div className="grid-2">
          <div className="field">
            <label>箱子标签</label>
            <input
              value={box.tag}
              onChange={(e) => onChange({ ...box, tag: e.target.value })}
              placeholder="例如：US-Claude / Research / Ephemeral"
            />
          </div>
          <div className="field">
            <label>指纹确定性种子（Identity Seed）</label>
            <div style={{ display: 'flex', gap: 8 }}>
              <input
                className="mono"
                style={{ flex: 1 }}
                value={box.hardware.identity_seed}
                onChange={(e) =>
                  onChange({
                    ...box,
                    hardware: { ...box.hardware, identity_seed: e.target.value },
                  })
                }
              />
              <button type="button" className="btn" onClick={onRegenSeed} title="重新生成独立指纹种子">
                <RefreshCw size={14} /> 刷新种子
              </button>
            </div>
            <span className="field-hint">同一箱子保持固定种子使指纹跨次稳定；点击刷新可切换全新硬件/字体微扰身份。</span>
          </div>
        </div>

        <div className="field">
          <label>启动时自动打开的网址（每行一个）</label>
          <textarea
            rows={3}
            className="mono"
            value={box.startup_urls.join('\n')}
            onChange={(e) =>
              onChange({
                ...box,
                startup_urls: e.target.value.split('\n'),
              })
            }
            placeholder="http://127.0.0.1:18420/self-test"
          />
          <span className="field-hint">
            建议保留内置自检页 <code className="mono">http://127.0.0.1:18420/self-test</code> 便于每次启动核验伪装状态。
          </span>
        </div>

        <div className="field">
          <label>备注说明</label>
          <input
            value={box.notes}
            onChange={(e) => onChange({ ...box, notes: e.target.value })}
            placeholder="记录该箱子的用途、对应节点或注意事项"
          />
        </div>

        <div style={{ display: 'flex', gap: 12, fontSize: 12, color: 'var(--muted)' }}>
          <span style={{ display: 'inline-flex', alignItems: 'center', gap: 5 }}>
            <ShieldCheck size={14} color="#10b981" /> Profile ID: <code className="mono">{box.id}</code>
          </span>
          {box.ephemeral && (
            <span style={{ display: 'inline-flex', alignItems: 'center', gap: 5, color: '#fcd34d' }}>
              <Flame size={14} /> 关闭窗口即销毁全部数据
            </span>
          )}
        </div>
      </section>
    </div>
  )
}
