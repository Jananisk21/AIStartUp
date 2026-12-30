import { useState } from 'react'
import { MessageCircle, X } from 'lucide-react'
import { Bot } from '../ui'
import { Composer, Messages, useChat } from './Chat'

export default function ChatWidget({ venture }) {
  const [open, setOpen] = useState(false), chat = useChat(venture.id)
  if (!open) return <button className="fab" onClick={() => setOpen(true)}><MessageCircle size={20} />Ask about this idea</button>
  return (
    <div className="widget" role="dialog" aria-label="Startup assistant"><header><Bot size={38} /><div className="grow"><b>Startup assistant</b><span>Knows the analysis of {venture.title}</span></div><button onClick={() => setOpen(false)} aria-label="Close"><X size={16} /></button></header>
      <div className="w-body">{!chat.msgs.length && <><div className="msg assistant"><div className="bub">Hello, what would you like to know about {venture.title}?</div></div><div className="chips">{['How can I improve my score?', 'Who are my competitors?', 'What are the main risks?'].map((q) => <button key={q} className="chip" onClick={() => chat.send(q)}>{q}</button>)}</div></>}<Messages chat={chat} /></div>
      <Composer chat={chat} /></div>
  )
}
