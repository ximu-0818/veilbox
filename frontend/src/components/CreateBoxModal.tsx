import { useState } from 'react'
import { Flame, Plus, X } from 'lucide-react'
import type { Catalogs } from '../types'

interface CreateBoxModalProps {
  catalogs: Catalogs | null
  onClose: () => void
  onCreate: (payload: { name: string; preset_id: string; ephemeral: boolean }) => Promise<void>
}

export function CreateBoxModal({ catalogs, onClose, onCreate }: CreateBoxModalProps) {
  const [name, setName] = useState('')
  const [presetId, setPresetId] = useState('us_west_clean')
  const [ephemeral, setEphemeral] = useState(false)
  const [submitting, setSubmitting] = useState(false)

  const handleSelectPreset = (id: string, defaultEphemeral: boolean) => {
    setPresetId(id)
    setEphemeral(defaultEphemeral)
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setSubmitting(true)
    try {
      await onCreate({
        name: name.trim() || '新建隐私伪装箱',
        preset_id: presetId,
        ephemeral,
      })
      onClose()
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <form className="modal" onClick={(e) => e.stopPropagation()} onSubmit={handleSubmit}>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
          <h2 style={{ margin: 0, fontSize: 17 }}>新建隔离环境</h2>
          <button type="button" className="btn ghost sm" onClick={onClose} aria-label="关闭">
            <X size={16} />
          </button>
        </div>

        <div className="field">
          <label>环境名称</label>
          <input
            autoFocus
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="例如：US West · 工作会话 / 临时检索环境"
          />
        </div>

        <div className="field">
          <label>选择起始环境模板（创建后全部参数均可自由深度定制）</label>
          <div className="preset-grid">
            {catalogs?.presets.map((p) => (
              <button
                type="button"
                key={p.id}
                className={`preset-option ${presetId === p.id ? 'selected' : ''}`}
                onClick={() => handleSelectPreset(p.id, p.ephemeral)}
              >
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 6 }}>
                  <strong style={{ fontSize: 13.5 }}>{p.title}</strong>
                  {p.ephemeral && <Flame size={14} color="#f59e0b" />}
                </div>
                <span style={{ fontSize: 12, color: 'var(--muted)', lineHeight: 1.4 }}>
                  {p.description}
                </span>
                <span className="mono" style={{ fontSize: 11, color: 'var(--ink-2)' }}>
                  {p.target_os.toUpperCase()} · {p.locale} · {p.timezone}
                </span>
              </button>
            ))}
          </div>
        </div>

        <label style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: 13, cursor: 'pointer' }}>
          <input
            type="checkbox"
            checked={ephemeral}
            onChange={(e) => setEphemeral(e.target.checked)}
          />
          启用临时隔离会话（关闭浏览器窗口后自动清除全部数据）
        </label>

        <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 8 }}>
          <button type="button" className="btn" onClick={onClose}>
            取消
          </button>
          <button type="submit" className="btn primary" disabled={submitting}>
            <Plus size={15} /> {submitting ? '正在创建…' : '创建环境'}
          </button>
        </div>
      </form>
    </div>
  )
}
