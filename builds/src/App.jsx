import React, { useState } from "react"
import { Canvas } from "@react-three/fiber"
import { OrbitControls, Sparkles } from "@react-three/drei"
import { EffectComposer, Bloom, Vignette, ChromaticAberration } from "@react-three/postprocessing"
import { useWebStore } from "./useWebStore"
import WebGraph from "./WebGraph"
import TensionSim from "./TensionSim"
import DebugWeb from "./DebugWeb"

function UIOverlay() {
  const { injectPromptNode, terminalLogs, audioLevel, setAudioLevel } = useWebStore()
  const [prompt, setPrompt] = useState("")
  const [listening, setListening] = useState(false)
  const [isProcessing, setIsProcessing] = useState(false)

  const executeCommand = async (commandText) => {
    if (!commandText.trim() || isProcessing) return
    const userPrompt = commandText
    setPrompt("")
    setIsProcessing(true)

    // 1. Spawns visual node immediately
    injectPromptNode(userPrompt)

    // 2. Call FastAPI Backend Bridge
    try {
      const response = await fetch("http://127.0.0.1:8000/api/prompt", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ prompt: userPrompt, node_id: Date.now() })
      })
      const result = await response.json()

      // 3. Update terminal with real execution logs
      useWebStore.setState((state) => ({
        terminalLogs: [...state.terminalLogs.slice(-4), result.log]
      }))
    } catch (err) {
      useWebStore.setState((state) => ({
        terminalLogs: [...state.terminalLogs.slice(-4), `> BACKEND_OFFLINE: Dispatched locally`]
      }))
    } finally {
      setIsProcessing(false)
    }
  }

  const handleKeyDown = (e) => {
    if (e.key === "Enter") {
      executeCommand(prompt)
    }
  }

  const startAudio = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
      const audioCtx = new (window.AudioContext || window.webkitAudioContext)()
      const analyser = audioCtx.createAnalyser()
      const source = audioCtx.createMediaStreamSource(stream)
      source.connect(analyser)
      analyser.fftSize = 64
      const dataArray = new Uint8Array(analyser.frequencyBinCount)

      setListening(true)
      const updateAudio = () => {
        analyser.getByteFrequencyData(dataArray)
        const avg = dataArray.reduce((a, b) => a + b, 0) / dataArray.length
        setAudioLevel(avg / 128)
        requestAnimationFrame(updateAudio)
      }
      updateAudio()
    } catch (err) {
      console.warn("Audio input restricted or unavailable:", err)
    }
  }

  return (
    <div style={{
      position: "absolute",
      top: 0,
      left: 0,
      width: "100%",
      height: "100%",
      pointerEvents: "none",
      zIndex: 10,
      display: "flex",
      flexDirection: "column",
      justifyContent: "space-between",
      padding: "20px",
      boxSizing: "border-box",
      fontFamily: "monospace"
    }}>
      {/* Top Header */}
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
        <div style={{ color: "#00f0ff", letterSpacing: "2px", fontWeight: "bold", textShadow: "0 0 10px #00f0ff" }}>
          SPIDER_CORE // PROMPT_ENGINE_v2
        </div>
        <button
          onClick={startAudio}
          style={{
            pointerEvents: "auto",
            background: listening ? "rgba(0, 240, 255, 0.2)" : "rgba(255, 0, 85, 0.2)",
            border: `1px solid ${listening ? "#00f0ff" : "#ff0055"}`,
            color: listening ? "#00f0ff" : "#ff0055",
            padding: "8px 16px",
            cursor: "pointer",
            borderRadius: "4px",
            fontSize: "12px"
          }}
        >
          {listening ? "● AUDIO_REACTIVE_ACTIVE" : "ENABLE_AUDIO_PULSE"}
        </button>
      </div>

      {/* Bottom Terminal & Quick-Click Action Chips */}
      <div style={{ width: "400px", pointerEvents: "auto", background: "rgba(5, 5, 10, 0.85)", border: "1px solid #00f0ff44", borderRadius: "8px", padding: "12px", backdropFilter: "blur(8px)" }}>
        <div style={{ height: "90px", overflowY: "auto", marginBottom: "8px", fontSize: "11px", color: "#88aaff" }}>
          {terminalLogs.map((log, i) => (
            <div key={i}>{log}</div>
          ))}
        </div>

        {/* Quick Action Chips */}
        <div style={{ display: "flex", gap: "6px", marginBottom: "8px", flexWrap: "wrap" }}>
          <button
            onClick={() => executeCommand("POSTGRES_LOGGER")}
            style={{ background: "rgba(0, 240, 255, 0.1)", border: "1px solid #00f0ff66", color: "#00f0ff", padding: "4px 8px", fontSize: "10px", borderRadius: "3px", cursor: "pointer" }}
          >
            + SPAWN DB NODE
          </button>
          <button
            onClick={() => executeCommand("Check system health")}
            style={{ background: "rgba(112, 0, 255, 0.15)", border: "1px solid #7000ff66", color: "#bb88ff", padding: "4px 8px", fontSize: "10px", borderRadius: "3px", cursor: "pointer" }}
          >
            ⚡ SYSTEM HEAL
          </button>
          <button
            onClick={() => executeCommand("n8n lead webhook")}
            style={{ background: "rgba(255, 0, 85, 0.15)", border: "1px solid #ff005566", color: "#ff88aa", padding: "4px 8px", fontSize: "10px", borderRadius: "3px", cursor: "pointer" }}
          >
            🌐 N8N DISPATCH
          </button>
        </div>

        <input
          type="text"
          value={prompt}
          disabled={isProcessing}
          onChange={(e) => setPrompt(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder={isProcessing ? "Processing execution..." : "Type custom prompt or click chip..."}
          style={{
            width: "100%",
            background: "#0a0a14",
            border: `1px solid ${isProcessing ? "#ff005588" : "#00f0ff88"}`,
            color: "#00f0ff",
            padding: "8px",
            borderRadius: "4px",
            outline: "none",
            boxSizing: "border-box"
          }}
        />
      </div>
    </div>
  )
}

export default function App() {
  const audioLevel = useWebStore((state) => state.audioLevel)

  return (
    <div style={{ width: "100vw", height: "100vh", background: "#030305", margin: 0, overflow: "hidden", position: "relative" }}>
      <UIOverlay />

      <Canvas camera={{ position: [0, 0, 8], fov: 55 }}>
        <color attach="background" args={["#030305"]} />
        
        <ambientLight intensity={0.4} />
        <pointLight position={[10, 10, 10]} intensity={2.5 + audioLevel} color="#00f0ff" />
        <pointLight position={[-10, -10, -5]} intensity={2} color="#ff0055" />

        <Sparkles count={150} scale={12} size={3 + audioLevel * 2} speed={0.4 + audioLevel * 0.5} color="#00f0ff" opacity={0.6} />

        <WebGraph />
        <TensionSim />
        <DebugWeb />

        <OrbitControls enablePan={true} enableZoom={true} enableRotate={true} />

        <EffectComposer>
          <Bloom luminanceThreshold={0.15} luminanceSmoothing={0.9} intensity={1.5 + audioLevel * 2} />
          <ChromaticAberration offset={[0.0015 + audioLevel * 0.002, 0.0015]} />
          <Vignette eskil={false} offset={0.1} darkness={1.1} />
        </EffectComposer>
      </Canvas>
    </div>
  )
}
