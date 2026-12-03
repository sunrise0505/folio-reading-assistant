import { useEffect, useState } from 'react'
import { api, errorText } from './api'
import { Button, Modal } from './ui'

type Part = {
  label: string
  text: string
  explanation: string
}

type Clause = Part & { parts: Part[]; modifiers: Part[] }
type Analysis = { sentence: string; clauses: Clause[] }

function AnalysisParts({ parts }: { parts: Part[] }) {
  return <dl className="syntax-parts">
    {parts.map(({ label, text, explanation }, index) => <div key={index}>
      <dt>{label}</dt>
      <dd><span lang="en">{text}</span><p>{explanation}</p></dd>
    </div>)}
  </dl>
}

export function SentenceAnalysis({ sentences, initialSentence, paragraph, close }: {
  sentences: string[]
  initialSentence?: string
  paragraph: number
  close: () => void
}) {
  const [index, setIndex] = useState(() => Math.max(0, sentences.indexOf(initialSentence ?? '')))
  const [attempt, setAttempt] = useState(0)
  const sentence = sentences[index]
  const [result, setResult] = useState<{ analysis?: Analysis; error?: string }>()
  const tooLong = !!sentence && Array.from(sentence).length > 1600

  useEffect(() => {
    if (!sentence || tooLong) return
    let current = true
    void api<Analysis>('/sentence-analysis', 'POST', { sentence }).then(analysis => {
      if (current) setResult({ analysis })
    }).catch(failure => {
      if (current) setResult({ error: errorText(failure) })
    })
    return () => { current = false }
  }, [index, sentence, tooLong, attempt])

  return <Modal title="长难句解析" close={close}>
    <div className="syntax-analysis">
      {sentences.length > 1 && <label className="field">第 {paragraph + 1} 段 · 选择句子
        <select autoFocus value={index} onChange={event => {
          setResult(undefined)
          setIndex(Number(event.target.value))
        }}>
          {sentences.map((value, position) => <option key={position} value={position}>
            {position + 1}. {value.length > 90 ? value.slice(0, 90) + '…' : value}
          </option>)}
        </select>
      </label>}
      {sentence ? <blockquote className="syntax-original" lang="en">{sentence}</blockquote> :
        <p className="muted">当前段落没有可解析的英文句子。可以返回阅读器，选中其他段落内的句子再试。</p>}
      {tooLong && <p className="form-error" role="alert">这一句超过 1600 个字符。请选择同段中的其他句子。</p>}
      {sentence && !tooLong && !result && <p role="status">正在分析句子结构…</p>}
      {result?.error && <div>
        <p className="form-error" role="alert">{result.error}</p>
        <Button variant="text" onClick={() => { setResult(undefined); setAttempt(value => value + 1) }}>重新解析</Button>
      </div>}
      {result?.analysis && <>
        <p className="syntax-note">先读主句，再看从句修饰或补充什么。「…」表示原文中间还有其他成分。本地自动标注供精读参考。</p>
        {result.analysis.clauses.map(({ label, text, explanation, parts, modifiers }, position) => <section key={position} className="syntax-clause">
          <h3>{label}</h3>
          <blockquote lang="en">{text}</blockquote>
          <p className="syntax-explanation">{explanation}</p>
          {parts.length > 0 && <AnalysisParts parts={parts} />}
          {modifiers.length > 0 && <details open={position === 0}>
            <summary>修饰成分（{modifiers.length}）</summary>
            <AnalysisParts parts={modifiers} />
          </details>}
        </section>)}
      </>}
    </div>
  </Modal>
}
