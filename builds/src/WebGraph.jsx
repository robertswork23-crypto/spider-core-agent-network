import React, { useEffect } from "react"
import { useWebStore } from "./useWebStore"

export default function WebGraph() {
  const { nodes, edges } = useWebStore()

  useEffect(() => {
    console.log(`[WebGraph] Initialized with ${nodes.length} nodes and ${edges.length} edges.`)
  }, [nodes, edges])

  return null
}
