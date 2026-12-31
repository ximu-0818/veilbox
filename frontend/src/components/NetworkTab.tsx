import { useState } from 'react'
import { Activity, Compass, Loader2, ShieldAlert } from 'lucide-react'
import { api } from '../api'
import type { BoxProfile, ProxyScheme, ProxyTestResult, WebRTCPolicy } from '../types'
import { ToggleRow } from './ToggleRow'

interface NetworkTabProps {
  box: BoxProfile
  onChange: (next: BoxProfile) => void
  onToast: (msg: string, err?: boolean) => void
}

export function NetworkTab({ box, onChange, onToast }: NetworkTabProps) {
  const [testing, setTesting] = useState(false)
  const [result, setResult] = useState<ProxyTestResult | null>(box.last_proxy_check)

  const p = box.proxy
  const patchProxy = (partial: Partial<typeof p>) =>
    onChange({ ...box, proxy: { ...p, ...partial } })

  const handleTest = async () => {
    setTesting(true)
    try {
      const res = await api.testProxy(p, box.id)
      setResult(res)
      onChange({ ...box, last_proxy_check: res })
      if (res.ok) {
        onToast(`代理可用：出口 ${res.exit_ip} (${res.country_code || res.country}) · ${res.latency_ms}ms`)
      } else {
        onToast(`代理连接失败：${res.error}`, true)
      }
    } catch (e) {
      onToast(e instanceof Error ? e.message : String(e), true)
    } finally {
      setTesting(false)
    }
  }

  const syncFromProxyResult = () => {
    if (!result || !result.ok) return
    onChange({
      ...box,
      proxy: {
        ...p,
        webrtc_spoof_ip: result.exit_ip || p.webrtc_spoof_ip,
      },
      locale_font: {
        ...box.locale_font,
        timezone_mode: 'manual',
        timezone: result.timezone || box.locale_font.timezone,
        latitude: result.latitude ?? box.locale_font.latitude,
        longitude: result.longitude ?? box.locale_font.longitude,
      },
    })
    onToast(`已将时区 (${result.timezone}) 与坐标同步为当前代理出口`)
  }

  return (
    <div className="section-stack">
      <section className="section">
        <div className="section-head">
          <h2>出口代理路由（通过 VeilBox 本地防漏桥接器）</h2>
          <p>原生支持带账密认证的 SOCKS5 / HTTP / HTTPS，浏览器绝不弹认证窗且零本地 DNS 解析</p>
        </div>

        <div className="grid-3">
          <div className="field">
            <label>代理协议</label>
            <select
              value={p.scheme}
              onChange={(e) => patchProxy({ scheme: e.target.value as ProxyScheme })}
            >
              <option value="socks5">SOCKS5（推荐，远程解析最稳）</option>
              <option value="http">HTTP CONNECT 代理</option>
              <option value="https">HTTPS TLS 加密代理</option>
              <option value="block_all">完全离线隔离（BLOCK_ALL）</option>
              <option value="direct">直连本机网络（仅调试，暴露 IP）</option>
            </select>
          </div>
          <div className="field">
            <label>代理主机 / IP</label>
            <input
              className="mono"
              disabled={p.scheme === 'direct' || p.scheme === 'block_all'}
              value={p.host}
              onChange={(e) => patchProxy({ host: e.target.value })}
              placeholder="127.0.0.1 或代理域名/IP"
            />
          </div>
          <div className="field">
            <label>代理端口</label>
            <input
              className="mono"
              type="number"
              disabled={p.scheme === 'direct' || p.scheme === 'block_all'}
              value={p.port}
              onChange={(e) => patchProxy({ port: Number(e.target.value) || 0 })}
              placeholder="7890"
            />
          </div>
        </div>

        <div className="grid-2">
          <div className="field">
            <label>认证用户名（选填）</label>
            <input
              className="mono"
              disabled={p.scheme === 'direct' || p.scheme === 'block_all'}
              value={p.username}
              onChange={(e) => patchProxy({ username: e.target.value })}
              placeholder="本地 Clash/v2ray 通常留空"
            />
          </div>
          <div className="field">
            <label>认证密码（选填）</label>
            <input
              className="mono"
              type="password"
              disabled={p.scheme === 'direct' || p.scheme === 'block_all'}
              value={p.password}
              onChange={(e) => patchProxy({ password: e.target.value })}
              placeholder="••••••••"
            />
          </div>
        </div>

        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 10 }}>
          <button type="button" className="btn" onClick={handleTest} disabled={testing}>
            {testing ? <Loader2 size={14} className="spin" /> : <Activity size={14} />}
            {testing ? '正在通过代理探测出口…' : '测试代理连通性与出口信息'}
          </button>
          {result?.ok && result.timezone && (
            <button type="button" className="btn" onClick={syncFromProxyResult}>
              <Compass size={14} /> 一键同步出口时区 ({result.timezone}) 与坐标
            </button>
          )}
        </div>

        {result && (
          <div className={`proxy-result ${result.ok ? 'ok' : 'err'}`}>
            {result.ok ? (
              <div className="kv-grid">
                <div className="kv-item">
                  <span className="kv-k">出口 IP</span>
                  <span className="kv-v">{result.exit_ip}</span>
                </div>
                <div className="kv-item">
                  <span className="kv-k">归属地区</span>
                  <span className="kv-v">
                    {[result.country_code, result.region, result.city].filter(Boolean).join(' / ') || result.country}
                  </span>
                </div>
                <div className="kv-item">
                  <span className="kv-k">出口时区</span>
                  <span className="kv-v">{result.timezone || '—'}</span>
                </div>
                <div className="kv-item">
                  <span className="kv-k">运营商 / ASN</span>
                  <span className="kv-v">{result.isp || '—'}</span>
                </div>
                <div className="kv-item">
                  <span className="kv-k">往返延迟</span>
                  <span className="kv-v">{result.latency_ms} ms</span>
                </div>
              </div>
            ) : (
              <div style={{ display: 'flex', alignItems: 'center', gap: 8, color: '#fca5a5', fontSize: 13 }}>
                <ShieldAlert size={16} />
                <span>代理探测失败：{result.error}</span>
              </div>
            )}
          </div>
        )}
      </section>

      <section className="section">
        <div className="section-head">
          <h2>DNS 防泄露与断网保护（Kill Switch）</h2>
          <p>堵死本地 DNS 解析、DoH 绕过、投机预取、IPv6 泄露与回环端口扫描</p>
        </div>

        <div className="toggle-list">
          <ToggleRow
            title="Kill Switch 断网保护（强推荐）"
            desc="上游代理中断或不可达时，本地桥接器直接拒绝所有外连，绝不回退本机直连暴露真实 IP。"
            checked={p.kill_switch}
            onChange={(kill_switch) => patchProxy({ kill_switch })}
          />
          <ToggleRow
            title="强制远程 DNS 解析（Zero Local DNS）"
            desc="开启 socks_remote_dns 并由桥接器透传原始域名至上游代理，本机操作系统与运营商看不到任何查询域名。"
            checked={p.force_remote_dns}
            onChange={(force_remote_dns) => patchProxy({ force_remote_dns })}
          />
          <ToggleRow
            title="禁用浏览器内置 DoH 绕过（network.trr.mode = 5）"
            desc="防止 Firefox 绕开代理直接连接第三方 DNS-over-HTTPS 服务器产生路径不一致。"
            checked={p.disable_doh_bypass}
            onChange={(disable_doh_bypass) => patchProxy({ disable_doh_bypass })}
          />
          <ToggleRow
            title="关闭 DNS 预取、链接预加载与投机连接"
            desc="禁止浏览器在你点击链接前偷偷向未访问域名发起 DNS 解析或 TLS 握手。"
            checked={p.disable_dns_prefetch}
            onChange={(disable_dns_prefetch) => patchProxy({ disable_dns_prefetch })}
          />
          <ToggleRow
            title="禁用 IPv6 防止双栈泄露"
            desc="关闭浏览器 IPv6 解析并在桥接器拦截非回环 IPv6 目标，防止本机 IPv6 绕过代理。"
            checked={p.disable_ipv6}
            onChange={(disable_ipv6) => patchProxy({ disable_ipv6 })}
          />
          <ToggleRow
            title="阻断网页探测本机 localhost 其他端口"
            desc="防止网页脚本扫描 127.0.0.1 识别你本机运行的代理客户端或开发服务（仅白名单放行 VeilBox 自检页）。"
            checked={p.block_localhost_probe}
            onChange={(block_localhost_probe) => patchProxy({ block_localhost_probe })}
          />
        </div>
      </section>

      <section className="section">
        <div className="section-head">
          <h2>WebRTC 真实 IP 防泄露策略</h2>
          <p>WebRTC 绕过代理走 UDP 探测 STUN 服务器是最常见的真实 IP 泄露途径</p>
        </div>

        <div className="grid-2">
          <div className="field">
            <label>WebRTC 处置策略</label>
            <select
              value={p.webrtc_policy}
              onChange={(e) => patchProxy({ webrtc_policy: e.target.value as WebRTCPolicy })}
            >
              <option value="block">彻底禁用 WebRTC（最高隐私，零泄露）</option>
              <option value="spoof">内核级伪装 WebRTC IP（兼容音视频站点）</option>
              <option value="proxy_only">仅允许经代理转发（禁用非代理 UDP）</option>
            </select>
          </div>
          <div className="field">
            <label>伪装 WebRTC IPv4（仅伪装模式需要）</label>
            <input
              className="mono"
              disabled={p.webrtc_policy !== 'spoof'}
              value={p.webrtc_spoof_ip}
              onChange={(e) => patchProxy({ webrtc_spoof_ip: e.target.value })}
              placeholder="留空或点击上方一键同步代理出口 IP"
            />
          </div>
        </div>
      </section>
    </div>
  )
}
