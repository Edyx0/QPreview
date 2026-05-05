import Editor from '@monaco-editor/react'

export default function YamlEditor({ value, onChange, readOnly = false, title = 'YAML Düzenleyici' }) {
  return (
    <div className="card editor-panel">
      <h3>{title}</h3>
      <div style={{ flex: 1, minHeight: 500, border: '1px solid #e5e7eb', borderRadius: 8, overflow: 'hidden' }}>
        <Editor
          height="100%"
          defaultLanguage="yaml"
          value={value}
          onChange={(val) => onChange(val || '')}
          theme="vs-light"
          options={{
            minimap: { enabled: false },
            fontSize: 14,
            fontFamily: "'Cascadia Code', 'Fira Code', monospace",
            wordWrap: readOnly ? 'off' : 'on',
            scrollBeyondLastLine: false,
            automaticLayout: true,
            readOnly,
          }}
        />
      </div>
    </div>
  )
}
