"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { apiRequest } from "@/lib/api/client";
import { ModulePage } from "@/components/trading/module-page";
import { Panel } from "@/components/ui/panel";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Bot, Send, Sparkles, User } from "lucide-react";

interface Message {
  sender: "mentor" | "user";
  text: string;
  time: string;
}

export default function MentorPage() {
  const [messages, setMessages] = useState<Message[]>([
    {
      sender: "mentor",
      text: "Good session! Based on today's NIFTY price action, market regime is trending bullish. Remember to keep risk per trade strictly <= 2.0% and respect your 15:20 IST exit window.",
      time: "10:30 IST",
    },
  ]);
  const [input, setInput] = useState("");

  const handleSend = () => {
    if (!input.trim()) return;
    const userMsg: Message = {
      sender: "user",
      text: input,
      time: "Now",
    };
    setMessages((prev) => [...prev, userMsg]);
    setInput("");

    // Canned AI response
    setTimeout(() => {
      const botMsg: Message = {
        sender: "mentor",
        text: "Analyzing your request... Currently, market indicators show RSI at 62 and strong put writing at 24,400. Maintain disciplined stop-loss placement.",
        time: "Now",
      };
      setMessages((prev) => [...prev, botMsg]);
    }, 1000);
  };

  return (
    <ModulePage
      title="Mentor AI Coaching Assistant"
      subtitle="Interactive AI trading mentor for bias configuration, real-time coaching feedback, and strategy alignment."
    >
      <Panel className="flex flex-col h-[650px] p-4 border-t-2 border-t-fuchsia-500">
        <div className="flex items-center justify-between border-b border-[var(--border)] pb-3 mb-4">
          <div className="flex items-center gap-2">
            <Bot className="h-5 w-5 text-fuchsia-400" />
            <h3 className="text-sm font-semibold text-white">Mentor AI Context & Bias Compiler</h3>
          </div>
          <Badge tone="profit">ONLINE · GEMINI 2.0 FLASH</Badge>
        </div>

        {/* Chat Stream */}
        <div className="flex-1 overflow-y-auto space-y-3 pr-2">
          {messages.map((msg, idx) => (
            <div
              key={idx}
              className={`flex items-start gap-3 ${
                msg.sender === "user" ? "flex-row-reverse" : "flex-row"
              }`}
            >
              <div
                className={`flex h-8 w-8 items-center justify-center rounded-full text-xs font-bold ${
                  msg.sender === "user"
                    ? "bg-[var(--accent)] text-black"
                    : "bg-fuchsia-600/30 text-fuchsia-300 border border-fuchsia-500/40"
                }`}
              >
                {msg.sender === "user" ? <User className="h-4 w-4" /> : <Bot className="h-4 w-4" />}
              </div>

              <div
                className={`max-w-[75%] rounded-xl p-3.5 text-xs font-mono leading-relaxed ${
                  msg.sender === "user"
                    ? "bg-[var(--accent)]/15 text-white border border-[var(--accent)]/30"
                    : "bg-white/5 text-white/90 border border-[var(--border)]"
                }`}
              >
                <div className="flex items-center justify-between text-[10px] text-[var(--muted)] mb-1">
                  <span className="font-bold">{msg.sender === "user" ? "Operator" : "Mentor AI"}</span>
                  <span>{msg.time}</span>
                </div>
                <p>{msg.text}</p>
              </div>
            </div>
          ))}
        </div>

        {/* Input Controls */}
        <div className="flex items-center gap-2 border-t border-[var(--border)] pt-3 mt-3">
          <Input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && handleSend()}
            placeholder="Ask Mentor AI about strategy bias, risk rules, or NIFTY setup..."
            className="bg-black/40 text-xs"
          />
          <Button onClick={handleSend} className="bg-fuchsia-600 hover:bg-fuchsia-700 text-white font-semibold">
            <Send className="h-4 w-4" />
          </Button>
        </div>
      </Panel>
    </ModulePage>
  );
}
