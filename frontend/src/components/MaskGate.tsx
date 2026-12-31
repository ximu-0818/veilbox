import { useEffect, useState } from 'react'
import {
  Clock,
  Globe,
  Layers,
  Loader2,
  Monitor,
  Play,
  Plus,
  Radar,
  Shield,
  SlidersHorizontal,
  Sparkles,
  Square,
  Wand2,
} from 'lucide-react'
import { api } from '../api'
import type { EnrichedBox, ProxyScheme, ProxyTestResult, TargetOS } from '../types'

interface MaskGateProps {
  boxes: EnrichedBox[]
  busyBoxId: string | null
  onLaunchMask: (boxId: string) => Promise<void>
  onStopMask: (boxId: string) => Promise<void>
  onConfigureMask: (boxId: string) => void
  onOpenCreate: () => void
  onBoxesUpdated: (boxes: EnrichedBox[], selectId?: string) => void
  onToast: (msg: string, err?: boolean) => void
}

export function MaskGate({
  boxes,
  busyBoxId,
  onLaunchMask,
  onStopMask,
  onConfigureMask,
  onOpenCreate,
  onBoxesUpdated,
  onToast,
}: MaskGateProps) {
  const [scheme, setScheme] = useState<ProxyScheme>('socks5')
  const [host, setHost] = useState('127.0.0.1')
  const [port, setPort] = useState(7890)
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [targetOs, setTargetOs] = useState<TargetOS>('windows')
  const [preferEnglish, setPreferEnglish] = useState(true)
  const [ephemeral, setEphemeral] = useState(false)

  const [detectedPorts, setDetectedPorts] = useState<
    Array<{ label: string; scheme: string; host: string; port: number }>
  >([])
  const [probe, setProbe] = useState<ProxyTestResult | null>(null)
  const [scanning, setScanning] = useState(false)
  const [generating, setGenerating] = useState(false)
  const [seeding, setSeeding] = useState(false)

  const runAutoDetect = async (useManual = false) => {
    setScanning(true)
    try {
      const res = await api.autoDetectProxy(
        useManual
          ? { scheme, host, port: Number(port), username, password }
          : undefined,
      )
      setDetectedPorts(res.detected_local_proxies)
      if (!useManual && res.selected_proxy) {
        setScheme(res.selected_proxy.scheme as ProxyScheme)
        setHost(res.selected_proxy.host)
        setPort(res.selected_proxy.port)
      }
      setProbe(res.probe)
      if (res.probe.ok) {
        onToast(
          `代理出口已确认：${res.probe.exit_ip} (${res.probe.country_code || res.probe.country} · ${res.probe.timezone})`,
        )
      } else if (useManual) {
        onToast(`代理探测失败：${res.probe.error}`, true)
      }
    } catch (e) {
      if (useManual) {
        onToast(e instanceof Error ? e.message : '代理探测失败', true)
      }
    } finally {
      setScanning(false)
    }
  }

  useEffect(() => {
    api
      .autoDetectProxy()
      .then((res) => {
        setDetectedPorts(res.detected_local_proxies)
        if (res.selected_proxy) {
          setScheme(res.selected_proxy.scheme as ProxyScheme)
          setHost(res.selected_proxy.host)
          setPort(res.selected_proxy.port)
        }
        if (res.probe.ok) {
          setProbe(res.probe)
        }
      })
      .catch(() => {})
  }, [])

  const handleAutoGenerate = async (launchImmediately: boolean) => {
    setGenerating(true)
    try {
      const created = await api.autoGenerateBox({
        scheme,
        host: host.trim() || '127.0.0.1',
        port: Number(port) || 7890,
        username,
        password,
        target_os: targetOs,
        prefer_english: preferEnglish,
        ephemeral,
        launch_immediately: launchImmediately,
      })
      const next = [...boxes.filter((b) => b.box.id !== created.box.id), created]
      onBoxesUpdated(next, created.box.id)
      onToast(
        launchImmediately
          ? `已生成环境「${created.box.name}」并启动浏览器`
          : `已生成并保存环境「${created.box.name}」`,
      )
    } catch (e) {
      onToast(e instanceof Error ? e.message : '自动生成失败', true)
    } finally {
      setGenerating(false)
    }
  }

  const handleSeedPresets = async () => {
    setSeeding(true)
    try {
      const res = await api.seedPresets()
      onBoxesUpdated(res.boxes)
      onToast(
        res.added_count > 0
          ? `已导入 ${res.added_count} 套预设环境`
          : '全部 6 套预设环境均已存在',
      )
    } catch (e) {
      onToast(e instanceof Error ? e.message : '导入预设失败', true)
    } finally {
      setSeeding(false)
    }
  }

  return (
    <div className="gate-scroll">
      <div className="gate-wrap">
        {/* Auto-Provisioning Workbench */}
        <section className="smart-panel">
          <div className="smart-head">
            <div>
              <h1>按代理出口智能配置隔离环境</h1>
              <p>
                自动检测本机代理端口并读取出口地理位置，生成时区、语言、无中文字体白名单与 DNS/WebRTC 策略完全自洽的浏览环境。
              </p>
            </div>
            <button
              type="button"
              className="btn"
              onClick={() => runAutoDetect(false)}
              disabled={scanning}
            >
              {scanning ? <Loader2 size={14} className="spin" /> : <Radar size={14} />}
              {scanning ? '正在扫描本机端口…' : '扫描本机代理'}
            </button>
          </div>

          {detectedPorts.length > 0 && (
            <div className="detected-row">
              <span className="detected-label">已检测本机代理：</span>
              {detectedPorts.map((dp) => {
                const active = dp.port === port && dp.scheme === scheme
                return (
                  <button
                    key={`${dp.scheme}-${dp.port}`}
                    type="button"
                    className={`port-chip ${active ? 'active' : ''}`}
                    onClick={() => {
                      setScheme(dp.scheme as ProxyScheme)
                      setHost(dp.host)
                      setPort(dp.port)
                    }}
                  >
                    <span className="mono">{dp.scheme.toUpperCase()}:{dp.port}</span>
                    <span>{dp.label}</span>
                  </button>
                )
              })}
            </div>
          )}

          <div className="smart-form">
            <div className="field">
              <label>代理协议</label>
              <select
                value={scheme}
                onChange={(e) => setScheme(e.target.value as ProxyScheme)}
              >
                <option value="socks5">SOCKS5</option>
                <option value="http">HTTP</option>
                <option value="https">HTTPS</option>
              </select>
            </div>
            <div className="field">
              <label>主机地址</label>
              <input
                className="mono"
                value={host}
                onChange={(e) => setHost(e.target.value)}
                placeholder="127.0.0.1"
              />
            </div>
            <div className="field">
              <label>端口</label>
              <input
                className="mono"
                type="number"
                value={port}
                onChange={(e) => setPort(Number(e.target.value) || 0)}
                placeholder="7890"
              />
            </div>
            <div className="field">
              <label>目标系统</label>
              <select
                value={targetOs}
                onChange={(e) => setTargetOs(e.target.value as TargetOS)}
              >
                <option value="windows">Windows 11</option>
                <option value="macos">macOS</option>
                <option value="linux">Linux</option>
              </select>
            </div>
            <div className="field">
              <label>语言与字体策略</label>
              <select
                value={preferEnglish ? 'en' : 'native'}
                onChange={(e) => setPreferEnglish(e.target.value === 'en')}
              >
                <option value="en">标准英文环境（最高通用性）</option>
                <option value="native">严格匹配出口地区语言</option>
              </select>
            </div>
          </div>

          <div className="smart-actions">
            <div style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: 14 }}>
              <label className="inline-check">
                <input
                  type="checkbox"
                  checked={ephemeral}
                  onChange={(e) => setEphemeral(e.target.checked)}
                />
                <span>临时隔离会话（退出自动清理数据）</span>
              </label>

              {probe?.ok && (
                <span className="pill ok mono">
                  <span className="dot live" />
                  {probe.exit_ip} · {probe.country_code} {probe.city} · {probe.timezone} · {probe.latency_ms}ms
                </span>
              )}
              {probe && !probe.ok && (
                <span className="pill warn">{probe.error}</span>
              )}
            </div>

            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8 }}>
              <button
                type="button"
                className="btn"
                onClick={() => runAutoDetect(true)}
                disabled={scanning || generating}
              >
                检测出口
              </button>
              <button
                type="button"
                className="btn"
                onClick={() => handleAutoGenerate(false)}
                disabled={generating}
              >
                <Wand2 size={14} /> 生成并保存
              </button>
              <button
                type="button"
                className="btn primary"
                onClick={() => handleAutoGenerate(true)}
                disabled={generating}
              >
                {generating ? <Loader2 size={14} className="spin" /> : <Sparkles size={14} />}
                {generating ? '正在生成并启动…' : '自动生成并启动'}
              </button>
            </div>
          </div>
        </section>

        {/* Environments Grid */}
        <section className="section">
          <div className="section-head">
            <div>
              <h2>隔离环境列表（{boxes.length}）</h2>
              <p>每个环境拥有独立存储目录、代理桥接端口与内核指纹参数，互不关联</p>
            </div>
            <div style={{ display: 'flex', gap: 8 }}>
              <button
                type="button"
                className="btn sm"
                onClick={handleSeedPresets}
                disabled={seeding}
              >
                <Layers size={13} /> 导入全部预设
              </button>
              <button type="button" className="btn sm" onClick={onOpenCreate}>
                <Plus size={13} /> 新建环境
              </button>
            </div>
          </div>

          <div className="mask-grid">
            {boxes.map((entry) => {
              const { box, audit, runtime } = entry
              const busy = busyBoxId === box.id
              const gCls =
                audit.grade === 'A+' || audit.grade === 'A'
                  ? 'g-a'
                  : audit.grade === 'B'
                    ? 'g-b'
                    : 'g-c'
              const proxyLabel =
                box.proxy.scheme === 'direct'
                  ? 'DIRECT'
                  : box.proxy.scheme === 'block_all'
                    ? 'OFFLINE'
                    : `${box.proxy.scheme.toUpperCase()} ${box.proxy.host}:${box.proxy.port}`

              return (
                <article
                  key={box.id}
                  className={`mask-tile ${runtime.running ? 'running' : ''}`}
                >
                  <div className="mask-tile-head">
                    <div className="mask-title-row">
                      <span
                        className={`dot ${runtime.running ? 'live' : ''}`}
                        style={!runtime.running ? { background: box.color } : undefined}
                      />
                      <strong>{box.name}</strong>
                    </div>
                    <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                      {box.ephemeral && <span className="tag-temp">临时会话</span>}
                      <span className={`grade ${gCls}`}>{audit.grade}</span>
                    </div>
                  </div>

                  <div className="env-meta-grid mono">
                    <div className="env-meta-cell">
                      <Monitor size={12} />
                      <span>{box.hardware.target_os.toUpperCase()} · {box.locale_font.primary_locale}</span>
                    </div>
                    <div className="env-meta-cell">
                      <Clock size={12} />
                      <span>{box.locale_font.timezone}</span>
                    </div>
                    <div className="env-meta-cell">
                      <Globe size={12} />
                      <span>{proxyLabel}</span>
                    </div>
                    <div className="env-meta-cell">
                      <Shield size={12} />
                      <span>{box.locale_font.block_host_fonts ? '字体已隔离' : '未隔离字体'}</span>
                    </div>
                  </div>

                  <p className="mask-desc">
                    {box.notes || '独立存储隔离、远程 DNS 解析、WebRTC 防泄露与宿主机字体隔离。'}
                  </p>

                  <div className="mask-tile-foot">
                    {runtime.running ? (
                      <button
                        type="button"
                        className="btn danger sm"
                        style={{ flex: 1 }}
                        disabled={busy}
                        onClick={() => onStopMask(box.id)}
                      >
                        <Square size={13} /> {busy ? '停止中…' : '停止运行'}
                      </button>
                    ) : (
                      <button
                        type="button"
                        className="btn primary sm"
                        style={{ flex: 1 }}
                        disabled={busy}
                        onClick={() => onLaunchMask(box.id)}
                      >
                        {busy ? <Loader2 size={13} className="spin" /> : <Play size={13} />}
                        {busy ? '正在启动…' : '启动环境'}
                      </button>
                    )}

                    <button
                      type="button"
                      className="btn sm"
                      onClick={() => onConfigureMask(box.id)}
                      title="编辑该环境的代理、时区、字体与底层参数"
                    >
                      <SlidersHorizontal size={13} /> 配置
                    </button>
                  </div>
                </article>
              )
            })}
          </div>
        </section>
      </div>
    </div>
  )
}
