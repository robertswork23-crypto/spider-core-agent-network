import React, { useRef } from "react"
import { useFrame, useThree } from "@react-three/fiber"
import { useWebStore } from "./useWebStore"
import * as THREE from "three"

export default function TensionSim() {
  const { nodes, edges, updatePositions, audioLevel } = useWebStore()
  const { raycaster, pointer, camera } = useThree()
  const plane = useRef(new THREE.Plane(new THREE.Vector3(0, 0, 1), 0))
  const mouse3D = useRef(new THREE.Vector3())

  useFrame(() => {
    // 1. Raycast mouse position onto 3D plane
    raycaster.setFromCamera(pointer, camera)
    raycaster.ray.intersectPlane(plane.current, mouse3D.current)

    // 2. Physics Simulation Loop
    const updatedNodes = nodes.map((node) => {
      if (node.pinned) return node

      let [x, y, z] = node.position
      let [ox, oy, oz] = node.oldPosition || node.position

      // Verlet momentum
      let vx = (x - ox) * 0.92
      let vy = (y - oy) * 0.92
      let vz = (z - oz) * 0.92

      // Cursor Repulsion Force Field
      const dx = x - mouse3D.current.x
      const dy = y - mouse3D.current.y
      const dist = Math.sqrt(dx * dx + dy * dy)
      if (dist < 2.5) {
        const force = (2.5 - dist) * 0.08
        vx += (dx / dist) * force
        vy += (dy / dist) * force
      }

      // Audio Vibration Force
      if (audioLevel > 0.1) {
        vx += (Math.random() - 0.5) * audioLevel * 0.05
        vy += (Math.random() - 0.5) * audioLevel * 0.05
      }

      return {
        ...node,
        position: [x + vx, y + vy, z + vz],
        oldPosition: [x, y, z]
      }
    })

    // 3. Spring Constraint Satisfaction
    for (let iter = 0; iter < 3; iter++) {
      edges.forEach((edge) => {
        const n1 = updatedNodes.find((n) => n.id === edge.source)
        const n2 = updatedNodes.find((n) => n.id === edge.target)
        if (!n1 || !n2) return

        const dx = n2.position[0] - n1.position[0]
        const dy = n2.position[1] - n1.position[1]
        const dz = n2.position[2] - n1.position[2]
        const dist = Math.sqrt(dx * dx + dy * dy + dz * dz) || 0.001
        const diff = (dist - edge.restLength) / dist * 0.5

        if (!n1.pinned) {
          n1.position[0] += dx * diff
          n1.position[1] += dy * diff
          n1.position[2] += dz * diff
        }
        if (!n2.pinned) {
          n2.position[0] -= dx * diff
          n2.position[1] -= dy * diff
          n2.position[2] -= dz * diff
        }
      })
    }

    updatePositions(updatedNodes)
  })

  return null
}
