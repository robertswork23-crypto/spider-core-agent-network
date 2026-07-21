import { create } from "zustand"

// Generates an 8-radial spider web with concentric rings
function generateSpiderWeb(radials = 8, rings = 3) {
  const nodes = [{ id: 0, position: [0, 0, 0], oldPosition: [0, 0, 0], pinned: false, label: "CORE_PROMPT" }]
  const edges = []
  
  let nodeId = 1
  for (let r = 1; r <= rings; r++) {
    const radius = r * 1.3
    const isOuterRing = r === rings

    for (let i = 0; i < radials; i++) {
      const angle = (i / radials) * Math.PI * 2
      const x = Math.cos(angle) * radius
      const y = Math.sin(angle) * radius
      const z = (Math.random() - 0.5) * 0.4

      nodes.push({
        id: nodeId,
        position: [x, y, z],
        oldPosition: [x, y, z],
        pinned: isOuterRing && i % 2 === 0, // Pin key outer anchors
        label: isOuterRing ? `ANCHOR_${i}` : `RING_${r}_${i}`
      })

      // Connect to inner ring node
      const innerTarget = r === 1 ? 0 : nodeId - radials
      edges.push({ source: nodeId, target: innerTarget, restLength: 1.3 })

      // Connect along the current spiral ring
      const sameRingStart = 1 + (r - 1) * radials
      const nextInRing = sameRingStart + ((i + 1) % radials)
      edges.push({ source: nodeId, target: nextInRing, restLength: (Math.PI * 2 * radius) / radials })

      nodeId++
    }
  }

  return { nodes, edges }
}

const initialWeb = generateSpiderWeb()

export const useWebStore = create((set, get) => ({
  nodes: initialWeb.nodes,
  edges: initialWeb.edges,
  audioLevel: 0,
  terminalLogs: ["> Procedural Web Mesh Generated", "> 8-Radial Anchor Matrix Online"],
  selectedNode: null,

  setSelectedNode: (node) => set({ selectedNode: node }),
  setAudioLevel: (level) => set({ audioLevel: level }),

  injectPromptNode: (label) => {
    const state = get()
    const newId = state.nodes.length
    const angle = Math.random() * Math.PI * 2
    const distance = 1.2 + Math.random() * 1.5

    const newNode = {
      id: newId,
      position: [Math.cos(angle) * distance, Math.sin(angle) * distance, (Math.random() - 0.5) * 1.5],
      oldPosition: [Math.cos(angle) * distance, Math.sin(angle) * distance, (Math.random() - 0.5) * 1.5],
      pinned: false,
      label: label.toUpperCase()
    }

    const newEdges = [
      { source: newId, target: 0, restLength: distance },
      { source: newId, target: Math.floor(Math.random() * (state.nodes.length - 1)) + 1, restLength: 1.8 }
    ]

    set({
      nodes: [...state.nodes, newNode],
      edges: [...state.edges, ...newEdges],
      terminalLogs: [...state.terminalLogs.slice(-4), `> Injected Node: ${label.toUpperCase()} [ID: ${newId}]`]
    })
  },

  updatePositions: (newNodes) => set({ nodes: newNodes })
}))
