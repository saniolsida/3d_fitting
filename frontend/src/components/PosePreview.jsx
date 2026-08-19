const POSE_CONNECTIONS = [
    [11, 12],

    [11, 13],
    [13, 15],

    [12, 14],
    [14, 16],

    [11, 23],
    [12, 24],
    [23, 24],

    [23, 25],
    [25, 27],
    [27, 29],
    [29, 31],
    [27, 31],

    [24, 26],
    [26, 28],
    [28, 30],
    [30, 32],
    [28, 32],
]


function PosePreview({ src, alt, pose }) {
    const landmarks = pose?.landmarks ?? []

    const waist = pose?.widths?.waist
    const hip = pose?.widths?.hip
    const chest = pose?.widths?.chest

    return (
        <div className="image-preview">
            <img src={src} alt={alt} />

            {chest?.normalized && (
                <div
                    className="chest-measurement-line"
                    style={{
                        left: `${chest.normalized.left * 100}%`,
                        top: `${chest.normalized.y * 100}%`,
                        width: `${(chest.normalized.right - chest.normalized.left) * 100
                            }%`,
                    }}
                >
                    {/* <span>가슴</span> */}
                </div>
            )}
            {waist?.normalized && (
                <div
                    className="waist-measurement-line"
                    style={{
                        left: `${waist.normalized.left * 100}%`,
                        top: `${waist.normalized.y * 100}%`,
                        width: `${(
                            waist.normalized.right -
                            waist.normalized.left
                        ) * 100
                            }%`,
                    }}
                >
                    {/* <span>허리</span> */}
                </div>
            )}

            {hip?.normalized && (
                <div
                    className="hip-measurement-line"
                    style={{
                        left: `${hip.normalized.left * 100}%`,
                        top: `${hip.normalized.y * 100}%`,
                        width: `${(
                            hip.normalized.right -
                            hip.normalized.left
                        ) * 100
                            }%`
                    }}
                >
                    {/* <span>엉덩이</span> */}
                </div>
            )}
            {pose?.detected && (
                <>
                    <svg
                        className="pose-lines"
                        viewBox="0 0 1 1"
                        preserveAspectRatio="none"
                        aria-hidden="true"
                    >
                        {POSE_CONNECTIONS.map(([startIndex, endIndex]) => {
                            const start = landmarks[startIndex]
                            const end = landmarks[endIndex]

                            if (
                                !start ||
                                !end ||
                                start.visibility < 0.5 ||
                                end.visibility < 0.5
                            ) {
                                return null
                            }

                            return (
                                <line
                                    key={`${startIndex}-${endIndex}`}
                                    x1={start.x}
                                    y1={start.y}
                                    x2={end.x}
                                    y2={end.y}
                                />
                            )
                        })}
                    </svg>

                    {landmarks
                        .filter((landmark) => landmark.visibility >= 0.5)
                        .map((landmark) => (
                            <span
                                className="pose-point"
                                key={`landmark-${landmark.index}`}
                                style={{
                                    left: `${landmark.x * 100}%`,
                                    top: `${landmark.y * 100}%`,
                                }}
                                title={`관절 ${landmark.index}`}
                            />
                        ))}
                </>
            )}
        </div>
    )
}

export default PosePreview