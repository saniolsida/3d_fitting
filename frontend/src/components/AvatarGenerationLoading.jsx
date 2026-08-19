function AvatarGenerationLoading({
    progress = null,
}) {
    const hasProgress =
        Number.isFinite(progress)

    const safeProgress = hasProgress
        ? Math.min(100, Math.max(0, progress))
        : null

    return (
        <div
            className="avatar-generation-loading"
            role="status"
            aria-live="polite"
        >
            <img
                className="avatar-generation-gif"
                src="/3d_loader.gif"
                alt="3D 아바타 생성 애니메이션"
            />

            <h2>3D 아바타를 생성하고 있습니다</h2>

            <p>
                사진을 분석하고 신체 치수를 3D 모델에
                적용하는 중입니다.
            </p>

            {hasProgress && (
                <strong className="avatar-progress-percent">
                    {Math.round(safeProgress)}%
                </strong>
            )}
        </div>
    )
}

export default AvatarGenerationLoading