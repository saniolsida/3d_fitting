function AvatarGenerationLoading() {
    return (
        <div
            className="avatar-generation-loading"
            role="status"
            aria-live="polite"
        >
            <div className="avatar-generation-spinner" />

            <h2>3D 아바타를 생성하고 있습니다</h2>

            <p>
                사진을 분석하고 신체 치수를 3D 모델에
                적용하는 중입니다.
            </p>
        </div>
    )
}

export default AvatarGenerationLoading