import { Suspense } from 'react'
import { Canvas } from '@react-three/fiber'
import {
    Bounds,
    Html,
    OrbitControls,
    useGLTF,
} from '@react-three/drei'

const AVATAR_URL = 'http://127.0.0.1:8000/avatar'

function AvatarModel() {
    const { scene } = useGLTF(AVATAR_URL)

    return <primitive object={scene} />
}

function LoadingAvatar() {
    return (
        <Html center>
            <p className="avatar-loading">
                아바타를 불러오는 중...
            </p>
        </Html>
    )
}


function AvatarViewer() {
    return (
        <div className="avatar-viewer">
            <Canvas
                camera={{
                    position: [2.5, 1.2, 3.5],
                    fov: 40,
                }}
            >
                <color
                    attach="background"
                    args={['#f5f7fb']}
                />

                <ambientLight intensity={2} />

                <directionalLight
                    position={[3, 4, 5]}
                    intensity={3}
                />

                <directionalLight
                    position={[-3, 2, -4]}
                    intensity={1.5}
                />

                <Suspense fallback={<LoadingAvatar />}>
                    <Bounds
                        fit
                        clip
                        observe
                        margin={1.15}
                    >
                        <AvatarModel />
                    </Bounds>
                </Suspense>

                <gridHelper
                    args={[
                        4,
                        20,
                        '#d0d5dd',
                        '#e4e7ec',
                    ]}
                />

                <OrbitControls
                    makeDefault
                    enablePan={false}
                    target={[0, 0.9, 0]}
                />
            </Canvas>
        </div>
    )
}


useGLTF.preload(AVATAR_URL)

export default AvatarViewer