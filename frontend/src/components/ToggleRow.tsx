interface ToggleRowProps {
  title: string
  desc: string
  checked: boolean
  onChange: (next: boolean) => void
  disabled?: boolean
}

export function ToggleRow({ title, desc, checked, onChange, disabled }: ToggleRowProps) {
  return (
    <div className="toggle-row">
      <div>
        <div className="toggle-title">{title}</div>
        <div className="toggle-desc">{desc}</div>
      </div>
      <button
        type="button"
        role="switch"
        aria-checked={checked}
        aria-label={title}
        disabled={disabled}
        className={`switch ${checked ? 'on' : ''}`}
        onClick={() => onChange(!checked)}
      />
    </div>
  )
}
