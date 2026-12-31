export type ProxyScheme = 'direct' | 'socks5' | 'http' | 'https' | 'block_all'
export type WebRTCPolicy = 'block' | 'spoof' | 'proxy_only'
export type TimezoneMode = 'manual' | 'auto_geoip'
export type GeoMode = 'block' | 'manual' | 'auto_geoip'
export type TargetOS = 'windows' | 'macos' | 'linux'
export type ReferrerPolicy = 'no_referrer' | 'strict_origin' | 'same_origin'

export interface ProxyConfig {
  scheme: ProxyScheme
  host: string
  port: number
  username: string
  password: string
  kill_switch: boolean
  force_remote_dns: boolean
  disable_doh_bypass: boolean
  disable_dns_prefetch: boolean
  disable_ipv6: boolean
  webrtc_policy: WebRTCPolicy
  webrtc_spoof_ip: string
  block_localhost_probe: boolean
}

export interface LocaleFontConfig {
  timezone_mode: TimezoneMode
  timezone: string
  primary_locale: string
  accept_languages: string[]
  geo_mode: GeoMode
  latitude: number | null
  longitude: number | null
  accuracy: number
  block_host_fonts: boolean
  font_preset: string
  allowed_fonts: string[]
  font_spacing_noise: boolean
}

export interface HardwareConfig {
  target_os: TargetOS
  screen_width: number
  screen_height: number
  viewport_width: number
  viewport_height: number
  device_pixel_ratio: number
  hardware_concurrency: number
  device_memory: number
  webgl_enabled: boolean
  webgl_vendor: string
  webgl_renderer: string
  canvas_anti_fp: boolean
  audio_anti_fp: boolean
  humanize_input: boolean
  identity_seed: string
}

export interface HardeningConfig {
  total_cookie_protection: boolean
  strict_tracking_protection: boolean
  https_only_mode: boolean
  kill_telemetry: boolean
  block_beacon_api: boolean
  disable_battery_api: boolean
  disable_gamepad_api: boolean
  disable_sensors: boolean
  disable_autofill: boolean
  disable_clipboard_events: boolean
  disable_service_workers: boolean
  clear_cache_on_exit: boolean
  resist_fingerprinting_extras: boolean
  referrer_policy: ReferrerPolicy
  block_images: boolean
  custom_camoufox_config: Record<string, unknown>
  custom_firefox_prefs: Record<string, unknown>
}

export interface ProxyTestResult {
  ok: boolean
  exit_ip: string
  country: string
  country_code: string
  region: string
  city: string
  isp: string
  timezone: string
  latitude: number | null
  longitude: number | null
  latency_ms: number
  error: string
}

export interface BoxProfile {
  id: string
  name: string
  tag: string
  color: string
  notes: string
  ephemeral: boolean
  startup_urls: string[]
  proxy: ProxyConfig
  locale_font: LocaleFontConfig
  hardware: HardwareConfig
  hardening: HardeningConfig
  last_proxy_check: ProxyTestResult | null
  created_at: string
  updated_at: string
}

export interface AuditFinding {
  id: string
  severity: 'critical' | 'warning' | 'pass'
  category: string
  title: string
  detail: string
  suggestion: string
}

export interface AuditReport {
  score: number
  grade: 'A+' | 'A' | 'B' | 'C' | 'D'
  critical_count: number
  warning_count: number
  pass_count: number
  findings: AuditFinding[]
}

export interface RuntimeStatus {
  box_id: string
  running: boolean
  pid: number | null
  bridge_port: number | null
  started_at: string | null
  ephemeral: boolean
  proxied_connections: number
  blocked_connections: number
  last_error: string
}

export interface EnrichedBox {
  box: BoxProfile
  audit: AuditReport
  runtime: RuntimeStatus
  disk_bytes: number
}

export interface SystemStatus {
  kernel: {
    installed: boolean
    version: string
    path: string
    engine: string
    error: string
    installing?: boolean
    install_message?: string
  }
  server_port: number
  data_dir?: string
  running_count: number
  total_boxes: number
  events: Array<{
    ts: string
    box_id: string
    level: string
    message: string
  }>
}

export interface Catalogs {
  presets: Array<{
    id: string
    title: string
    description: string
    tag: string
    color: string
    ephemeral: boolean
    target_os: TargetOS
    timezone: string
    locale: string
  }>
  font_presets: Record<string, { label: string; os: string; fonts: string[] }>
  timezones: Array<{ tz: string; label: string; locale: string; country: string }>
  locales: Array<{ code: string; label: string; accept: string[] }>
}
