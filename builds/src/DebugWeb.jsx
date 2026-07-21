import React from "react"
import { useWebStore } from "./useWebStore"
import { Line, Html } from "@react-three/drei"

export default function DebugWeb() {
  const { nodes, edges, setSelectedNode } = useWebStore()

  return (
    <group>
      {/* High-Aura Nodes with Spatial Labels */}
      {nodes.map((node) => {
        const isPinned = node.pinned
        const isCore = node.id === 0
        const primaryColor = isCore ? "#00f0ff" : isPinned ? "#ff0055" : "#7000ff"

        return (
          <group 
            key={node.id} 
            position={node.position}
            onClick={(e) => {
              e.stopPropagation()
              setSelectedNode(node)
            }}
          >
            {/* Inner Core */}
            <mesh>
              <sphereGeometry args={[isCore ? 0.28 : 0.16, 32, 32]} />
              <meshBasicMaterial color={primaryColor} />
            </mesh>

            {/* Glass Outer Shield */}
            <mesh>
              <sphereGeometry args={[isCore ? 0.38 : 0.24, 32, 32]} />
              <meshPhysicalMaterial
                color={primaryColor}
                roughness={0.1}
                metalness={0.2}
                transmission={0.6}
                thickness={0.5}
                transparent
                opacity={0.8}
              />
            </mesh>

            {/* Floating Spatial Label */}
            <Html distanceFactor={12} position={[0, 0.35, 0]} center style={{ pointerEvents: "none" }}>
              <div style={{
                background: "rgba(3, 3, 8, 0.85)",
                border: `1px solid ${primaryColor}`,
                color: primaryColor,
                padding: "2px 6px",
                borderRadius: "4px",
                fontSize: "10px",
                fontFamily: "monospace",
                whiteSpace: "nowrap",
                boxShadow: `0 0 8px ${primaryColor}66`
              }}>
                {node.label || `NODE_${node.id}`}
              </div>
            </Html>
          </group>
        )
      })}

      {/* Glowing Web Strands */}
      {edges.map((edge, idx) => {
        const sourceNode = nodes.find((n) => n.id === edge.source)
        const targetNode = nodes.find((n) => n.id === edge.target)

        if (!sourceNode || !targetNode) return null

        return (
          <Line
            key={idx}
            points={[sourceNode.position, targetNode.position]}
            color="#00f0ff"
            lineWidth={2.2}
            transparent
            opacity={0.7}
          />
        )
      })}
    </group>
  )
}
