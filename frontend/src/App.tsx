import { useCallback, useEffect, useMemo, useState } from 'react'
import {
  Copy,
  Cpu,
  Download,
  Eraser,
  Flame,
  Globe,
  Languages,
  LayoutGrid,
  Lock,
  Play,
  Plus,
  Save,
  Search,
  Shield,
  ShieldCheck,
  SlidersHorizontal,
  Square,
  Trash2,
} from 'lucide-react'
import { api } from './api'
import { AuditTab } from './components/AuditTab'
import { CreateBoxModal } from './components/CreateBoxModal'
import { HardeningTab } from './components/HardeningTab'
import { HardwareTab } from './components/HardwareTab'
import { LocaleFontsTab } from './components/LocaleFontsTab'
import { MaskGate } from './components/MaskGate'
import { NetworkTab } from './components/NetworkTab'
import type { BoxProfile, Catalogs, EnrichedBox, SystemStatus } from './types'

type ViewMode = 'gate' | 'lab'
type TabKey = 'audit' | 'network' | 'locale' | 'hardware' | 'hardening'

export default function App() {
  const [viewMode, setViewMode] = useState<ViewMode>('gate')
  const [system, setSystem] = useState<SystemStatus | null>(null)
  const [catalogs, setCatalogs] = useState<Catalogs | null>(null)
  const [boxes, setBoxes] = useState<EnrichedBox[]>([])
  const [selectedId, setSelectedId] = useState<string | null>(null)
  const [draft, setDraft] = useState<BoxProfile | null>(null)
  const [dirty, setDirty] = useState(false)
  const [tab, setTab] = useState<TabKey>('audit')
  const [query, setQuery] = useState('')
  const [showCreate, setShowCreate] = useState(false)
  const [busyAction, setBusyAction] = useState<string | null>(null)
  const [busyBoxId, setBusyBoxId] = useState<string | null>(null)
  const [toast, setToast] = useState<{ msg: string; err?: boolean } | null>(null)

  const showToast = useCallback((msg: string, err = false) => {
    setToast({ msg, err })
  }, [])

  useEffect(() => {
    if (!toast) return
    const id = setTimeout(() => setToast(null), 4200)
    return () => clearTimeout(id)
  }, [toast])

  const refreshAll = useCallback(async (preserveSelection = true) => {
    try {
      const [sys, list] = await Promise.all([api.getSystemStatus(), api.listBoxes()])
      setSystem(sys)
      setBoxes(list)
      setSelectedId((prev) => {
        if (preserveSelection && prev && list.some((b) => b.box.id === prev)) return prev
        return list[0]?.box.id ?? null
      })
    } catch (e) {
      showToast(e instanceof Error ? e.message : '无法连接 VeilBox 后端服务', true)
    }
  }, [showToast])

  useEffect(() => {
    refreshAll(false)
    api.getCatalogs().then(setCatalogs).catch(() => {})
  }, [refreshAll])

  // Poll runtime status every 3s without overwriting unsaved draft edits
  useEffect(() => {
    const id = setInterval(() => {
      api.getSystemStatus().then(setSystem).catch(() => {})
      api.listBoxes().then((list) => setBoxes(list)).catch(() => {})
    }, 3000)
    return () => clearInterval(id)
  }, [])

  const selectedEntry = useMemo(
    () => boxes.find((b) => b.box.id === selectedId) ?? null,
    [boxes, selectedId],
  )

  useEffect(() => {
    if (!selectedEntry) {
      setDraft(null)
      setDirty(false)
      return
    }
    if (!dirty || draft?.id !== selectedEntry.box.id) {
      setDraft(selectedEntry.box)
      setDirty(false)
    }
  }, [selectedEntry, dirty, draft?.id])

  const handleDraftChange = (next: BoxProfile) => {
    setDraft(next)
    setDirty(true)
  }

  const handleSave = async (): Promise<EnrichedBox | null> => {
    if (!draft) return null
    setBusyAction('save')
    try {
      const updated = await api.updateBox(draft.id, draft)
      setBoxes((prev) => prev.map((item) => (item.box.id === updated.box.id ? updated : item)))
      setDraft(updated.box)
      setDirty(false)
      showToast('配置已保存并重新完成隐私自洽体检')
      return updated
    } catch (e) {
      showToast(e instanceof Error ? e.message : '保存失败', true)
      return null
    } finally {
      setBusyAction(null)
    }
  }

  const launchMaskById = async (boxId: string, minimizeLauncher: boolean) => {
    setBusyBoxId(boxId)
    setBusyAction('launch')
    try {
      const updated = await api.launchBox(boxId, minimizeLauncher)
      setBoxes((prev) => prev.map((item) => (item.box.id === updated.box.id ? updated : item)))
      showToast(`已启动环境「${updated.box.name}」，防漏代理桥接与隐私配置已生效`)
    } catch (e) {
      showToast(e instanceof Error ? e.message : '启动失败', true)
    } finally {
      setBusyBoxId(null)
      setBusyAction(null)
    }
  }

  const stopMaskById = async (boxId: string) => {
    setBusyBoxId(boxId)
    setBusyAction('stop')
    try {
      const updated = await api.stopBox(boxId)
      setBoxes((prev) => prev.map((item) => (item.box.id === updated.box.id ? updated : item)))
      showToast(
        updated.box.ephemeral
          ? `已关闭临时会话「${updated.box.name}」并清除全部本地数据`
          : `已停止环境「${updated.box.name}」`,
      )
    } catch (e) {
      showToast(e instanceof Error ? e.message : '停止失败', true)
    } finally {
      setBusyBoxId(null)
      setBusyAction(null)
    }
  }

  const handleLaunchFromLab = async () => {
    if (!draft) return
    if (dirty) {
      const saved = await handleSave()
      if (!saved) return
    }
    await launchMaskById(draft.id, false)
  }

  const handleCreate = async (payload: { name: string; preset_id: string; ephemeral: boolean }) => {
    const created = await api.createBox(payload)
    setBoxes((prev) => [...prev, created])
    setSelectedId(created.box.id)
    setDraft(created.box)
    setDirty(false)
    setViewMode('lab')
    setTab('network')
    showToast(`已创建环境「${created.box.name}」`)
  }

  const handleClone = async () => {
    if (!draft) return
    setBusyAction('clone')
    try {
      const cloned = await api.cloneBox(draft.id)
      setBoxes((prev) => [...prev, cloned])
      setSelectedId(cloned.box.id)
      setDraft(cloned.box)
      setDirty(false)
      showToast(`已克隆为「${cloned.box.name}」（已分配全新指纹种子）`)
    } catch (e) {
      showToast(e instanceof Error ? e.message : '克隆失败', true)
    } finally {
      setBusyAction(null)
    }
  }

  const handleRegenSeed = async () => {
    if (!draft) return
    try {
      const updated = await api.regenerateSeed(draft.id)
      setBoxes((prev) => prev.map((item) => (item.box.id === updated.box.id ? updated : item)))
      setDraft((prev) => (prev ? { ...prev, hardware: updated.box.hardware } : updated.box))
      showToast(`已生成新指纹种子：${updated.box.hardware.identity_seed}`)
    } catch (e) {
      showToast(e instanceof Error ? e.message : '刷新种子失败', true)
    }
  }

  const handleWipe = async () => {
    if (!draft) return
    if (!window.confirm(`确认清空「${draft.name}」的 Cookie、缓存和全部本地浏览数据？配置参数将保留。`)) return
    setBusyAction('wipe')
    try {
      const updated = await api.wipeBox(draft.id)
      setBoxes((prev) => prev.map((item) => (item.box.id === updated.box.id ? updated : item)))
      showToast('已彻底清空该环境的本地浏览数据')
    } catch (e) {
      showToast(e instanceof Error ? e.message : '清空失败', true)
    } finally {
      setBusyAction(null)
    }
  }

  const handleDelete = async () => {
    if (!draft) return
    if (!window.confirm(`确认永久删除环境「${draft.name}」及其所有隔离数据？`)) return
    setBusyAction('delete')
    try {
      await api.deleteBox(draft.id)
      const nextList = boxes.filter((b) => b.box.id !== draft.id)
      setBoxes(nextList)
      setSelectedId(nextList[0]?.box.id ?? null)
      setDirty(false)
      showToast('已永久删除该环境')
    } catch (e) {
      showToast(e instanceof Error ? e.message : '删除失败', true)
    } finally {
      setBusyAction(null)
    }
  }

  const filteredBoxes = useMemo(() => {
    const q = query.trim().toLowerCase()
    if (!q) return boxes
    return boxes.filter(
      (b) =>
        b.box.name.toLowerCase().includes(q) ||
        b.box.tag.toLowerCase().includes(q) ||
        b.box.locale_font.timezone.toLowerCase().includes(q),
    )
  }, [boxes, query])

  const runtime = selectedEntry?.runtime
  const audit = selectedEntry?.audit

  return (
    <div className="shell">
      {/* Top Status Bar */}
      <header className="topbar">
        <div style={{ display: 'flex', alignItems: 'center', gap: 18 }}>
          <div className="brand">
            <div className="brand-mark">
              <Shield size={16} strokeWidth={2.2} />
            </div>
            <span>VeilBox</span>
          </div>

          <div className="mode-switch" role="tablist" aria-label="视图模式">
            <button
              type="button"
              role="tab"
              aria-selected={viewMode === 'gate'}
              className={`mode-btn ${viewMode === 'gate' ? 'active' : ''}`}
              onClick={() => setViewMode('gate')}
            >
              <LayoutGrid size={14} /> 环境列表
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={viewMode === 'lab'}
              className={`mode-btn ${viewMode === 'lab' ? 'active' : ''}`}
              onClick={() => setViewMode('lab')}
            >
              <SlidersHorizontal size={14} /> 高级配置
            </button>
          </div>
        </div>

        <div className="topbar-meta">
          <span className={`pill ${system?.kernel.installed ? 'ok' : 'warn'}`}>
            <span className={`dot ${system?.kernel.installed ? 'live' : 'warn'}`} />
            {system?.kernel.installed
              ? `Camoucat ${system.kernel.version}`
              : system?.kernel.installing
                ? '正在下载隐私内核…'
                : '隐私内核未安装'}
          </span>
          {system && !system.kernel.installed && (
            <button
              type="button"
              className="btn sm primary"
              disabled={Boolean(system.kernel.installing)}
              onClick={async () => {
                try {
                  const res = await api.installKernel()
                  showToast(res.message || '已开始后台下载 Camoucat 隐私内核')
                  api.getSystemStatus().then(setSystem).catch(() => {})
                } catch (e) {
                  showToast(e instanceof Error ? e.message : '启动下载失败', true)
                }
              }}
            >
              <Download size={13} />
              {system.kernel.installing ? '下载中…' : '一键安装内核'}
            </button>
          )}
          <span className="pill mono">
            运行中 {system?.running_count ?? 0} / {system?.total_boxes ?? boxes.length}
          </span>
        </div>
      </header>

      {/* Main Content: Mask Gate vs Full Lab Studio */}
      {viewMode === 'gate' ? (
        <MaskGate
          boxes={boxes}
          busyBoxId={busyBoxId}
          onLaunchMask={(id) => launchMaskById(id, true)}
          onStopMask={(id) => stopMaskById(id)}
          onConfigureMask={(id) => {
            setSelectedId(id)
            setDirty(false)
            setViewMode('lab')
          }}
          onOpenCreate={() => setShowCreate(true)}
          onBoxesUpdated={(next, selectId) => {
            setBoxes(next)
            if (selectId) setSelectedId(selectId)
          }}
          onToast={showToast}
        />
      ) : (
        <div className="workspace">
          {/* Sidebar */}
          <aside className="sidebar">
            <div className="sidebar-tools">
              <button
                type="button"
                className="btn primary"
                style={{ width: '100%' }}
                onClick={() => setShowCreate(true)}
              >
                <Plus size={15} /> 新建隔离环境
              </button>
              <div className="search-wrap">
                <Search size={14} />
                <input
                  value={query}
                  onChange={(e) => setQuery(e.target.value)}
                  placeholder="搜索环境名称、标签、时区…"
                />
              </div>
            </div>

            <div className="box-list">
              {filteredBoxes.map((entry) => {
                const isSelected = entry.box.id === selectedId
                const gCls =
                  entry.audit.grade === 'A+' || entry.audit.grade === 'A'
                    ? 'g-a'
                    : entry.audit.grade === 'B'
                      ? 'g-b'
                      : 'g-c'
                return (
                  <button
                    key={entry.box.id}
                    type="button"
                    className={`box-item ${isSelected ? 'active' : ''}`}
                    onClick={() => {
                      if (dirty && !window.confirm('当前环境有未保存修改，切换将放弃修改，确认继续？')) return
                      setDirty(false)
                      setSelectedId(entry.box.id)
                    }}
                  >
                    <div className="box-item-top">
                      <div className="box-item-name">
                        <span
                          className={`dot ${entry.runtime.running ? 'live' : ''}`}
                          title={entry.runtime.running ? '运行中' : '已停止'}
                        />
                        <span>{entry.box.name}</span>
                        {entry.box.ephemeral && <Flame size={13} color="#f59e0b" />}
                      </div>
                      <span className={`grade ${gCls}`}>{entry.audit.grade}</span>
                    </div>
                    <div className="box-item-meta mono">
                      <span>
                        {entry.box.hardware.target_os.toUpperCase()} · {entry.box.locale_font.primary_locale}
                      </span>
                      <span>
                        {entry.box.proxy.scheme === 'direct'
                          ? 'DIRECT'
                          : entry.box.proxy.scheme === 'block_all'
                            ? 'OFFLINE'
                            : `${entry.box.proxy.scheme.toUpperCase()}:${entry.box.proxy.port}`}
                      </span>
                    </div>
                  </button>
                )
              })}
              {filteredBoxes.length === 0 && (
                <div style={{ padding: 20, textAlign: 'center', color: 'var(--muted)', fontSize: 13 }}>
                  没有匹配的隔离环境
                </div>
              )}
            </div>
          </aside>

          {/* Right Detail Studio */}
          <main className="detail-pane">
            {draft && selectedEntry && runtime && audit ? (
              <>
                <div className="detail-header">
                  <div className="detail-header-top">
                    <div className="title-group">
                      <input
                        className="title-input"
                        value={draft.name}
                        onChange={(e) => handleDraftChange({ ...draft, name: e.target.value })}
                        aria-label="面具名称"
                      />
                      {dirty && <span className="pill warn">有未保存修改</span>}
                      {runtime.running && (
                        <span className="pill ok mono">
                          <span className="dot live" />
                          运行中 · 桥接 :{runtime.bridge_port ?? 'DIRECT'}
                        </span>
                      )}
                    </div>

                    <div className="actions-row">
                      {dirty && (
                        <button
                          type="button"
                          className="btn"
                          onClick={handleSave}
                          disabled={busyAction !== null}
                        >
                          <Save size={14} /> 保存配置
                        </button>
                      )}

                      {runtime.running ? (
                        <button
                          type="button"
                          className="btn danger"
                          onClick={() => stopMaskById(draft.id)}
                          disabled={busyAction !== null}
                        >
                          <Square size={14} /> {busyAction === 'stop' ? '正在停止…' : '停止运行'}
                        </button>
                      ) : (
                        <button
                          type="button"
                          className="btn primary"
                          onClick={handleLaunchFromLab}
                          disabled={busyAction !== null}
                        >
                          <Play size={14} /> {busyAction === 'launch' ? '正在启动…' : '启动环境'}
                        </button>
                      )}

                      <button
                        type="button"
                        className="btn ghost sm"
                        onClick={handleClone}
                        disabled={busyAction !== null}
                        title="克隆环境"
                      >
                        <Copy size={14} />
                      </button>
                      <button
                        type="button"
                        className="btn ghost sm"
                        onClick={handleWipe}
                        disabled={busyAction !== null}
                        title="清空本地 Cookie 与缓存"
                      >
                        <Eraser size={14} />
                      </button>
                      <button
                        type="button"
                        className="btn ghost sm"
                        onClick={handleDelete}
                        disabled={busyAction !== null}
                        title="永久删除环境"
                      >
                        <Trash2 size={14} />
                      </button>
                    </div>
                  </div>

                  <nav className="tabs" role="tablist">
                    <button
                      type="button"
                      role="tab"
                      aria-selected={tab === 'audit'}
                      className={`tab ${tab === 'audit' ? 'active' : ''}`}
                      onClick={() => setTab('audit')}
                    >
                      <ShieldCheck size={15} /> 体检与总览 ({audit.score})
                    </button>
                    <button
                      type="button"
                      role="tab"
                      aria-selected={tab === 'network'}
                      className={`tab ${tab === 'network' ? 'active' : ''}`}
                      onClick={() => setTab('network')}
                    >
                      <Globe size={15} /> 网络、代理与 DNS
                    </button>
                    <button
                      type="button"
                      role="tab"
                      aria-selected={tab === 'locale'}
                      className={`tab ${tab === 'locale' ? 'active' : ''}`}
                      onClick={() => setTab('locale')}
                    >
                      <Languages size={15} /> 时区、语言与字体
                    </button>
                    <button
                      type="button"
                      role="tab"
                      aria-selected={tab === 'hardware'}
                      className={`tab ${tab === 'hardware' ? 'active' : ''}`}
                      onClick={() => setTab('hardware')}
                    >
                      <Cpu size={15} /> 系统与硬件指纹
                    </button>
                    <button
                      type="button"
                      role="tab"
                      aria-selected={tab === 'hardening'}
                      className={`tab ${tab === 'hardening' ? 'active' : ''}`}
                      onClick={() => setTab('hardening')}
                    >
                      <Lock size={15} /> 隐私加固与底层 JSON
                    </button>
                  </nav>
                </div>

                <div className="detail-body">
                  {tab === 'audit' && (
                    <AuditTab
                      box={draft}
                      audit={audit}
                      runtime={runtime}
                      diskBytes={selectedEntry.disk_bytes}
                      onChange={handleDraftChange}
                      onRegenSeed={handleRegenSeed}
                    />
                  )}
                  {tab === 'network' && (
                    <NetworkTab box={draft} onChange={handleDraftChange} onToast={showToast} />
                  )}
                  {tab === 'locale' && (
                    <LocaleFontsTab box={draft} catalogs={catalogs} onChange={handleDraftChange} />
                  )}
                  {tab === 'hardware' && (
                    <HardwareTab box={draft} onChange={handleDraftChange} />
                  )}
                  {tab === 'hardening' && (
                    <HardeningTab box={draft} onChange={handleDraftChange} />
                  )}
                </div>
              </>
            ) : (
              <div style={{ padding: 48, textAlign: 'center', color: 'var(--muted)' }}>
                点击左侧「新建伪装面具」创建你的第一个隔离隐私环境。
              </div>
            )}
          </main>
        </div>
      )}

      {showCreate && (
        <CreateBoxModal
          catalogs={catalogs}
          onClose={() => setShowCreate(false)}
          onCreate={handleCreate}
        />
      )}

      {toast && (
        <div className={`toast ${toast.err ? 'err' : ''}`}>
          <span>{toast.msg}</span>
        </div>
      )}
    </div>
  )
}
