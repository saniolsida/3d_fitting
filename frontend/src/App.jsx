import { useState, useEffect, useRef } from 'react'
import './App.css'
import PosePreview from './components/PosePreview'
import PageNavigation from './components/PageNavigation'
import AvatarViewer from './components/AvatarViewer'
import AvatarGenerationLoading from './components/AvatarGenerationLoading'

const ALLOWED_IMAGE_TYPES = [
  'image/jpeg', 'image/png', 'image/webp'
]

const MAX_IMAGE_SIZE = 10 * 1024 * 1024
const SHIRT_TEMPLATE_HEIGHT_CM = 187

function App() {
  const [currentPage, setCurrentPage] = useState('registration')
  const [height, setHeight] = useState('187')
  const [weight, setWeight] = useState('84')
  const [waist, setWaist] = useState('82')
  const [gender, setGender] = useState('male')

  const [submittedData, setSubmittedData] = useState(null)

  const [frontImage, setFrontImage] = useState(null)
  const [sideImage, setSideImage] = useState(null)

  const resultRef = useRef(null)

  const [frontPreview, setFrontPreview] = useState(null)
  const [sidePreview, setSidePreview] = useState(null)

  const [frontImageError, setFrontImageError] = useState('')
  const [sideImageError, setSideImageError] = useState('')

  const [isSubmitting, setIsSubmitting] = useState(false)
  const [submitError, setSubmitError] = useState('')
  const [jobProgress, setJobProgress] = useState(null)
  const [isShirtVisible, setIsShirtVisible] = useState(true)

  useEffect(() => {
    if (!frontImage) {
      setFrontPreview(null)
      return
    }

    const objectUrl = URL.createObjectURL(frontImage)

    setFrontPreview(objectUrl)
    return () => {
      URL.revokeObjectURL(objectUrl)
    }
  }, [frontImage])

  useEffect(() => {
    if (!sideImage) {
      setSidePreview(null)
      return
    }

    const objectUrl = URL.createObjectURL(sideImage)

    setSidePreview(objectUrl)

    return () => {
      URL.revokeObjectURL(objectUrl)
    }
  }, [sideImage])

  useEffect(() => {
    if (submittedData && resultRef.current) {
      resultRef.current.scrollIntoView({
        behavior: 'smooth',
        block: 'start',
      })
    }
  }, [submittedData])

  function validateImage(file) {
    if (!ALLOWED_IMAGE_TYPES.includes(file.type)) {
      return "JPEG, PNG, WebP 이미지만 선택할 수 있습니다."
    }

    if (file.size > MAX_IMAGE_SIZE) {
      return '이미지 크기는 10MB 이하여야 합니다.'
    }
  }

  function handleImageChange(event, setImage, setError) {
    const file = event.target.files?.[0] ?? null

    if (!file) {
      setImage(null)
      setError('')
      return
    }

    const errorMessage = validateImage(file)

    if (errorMessage) {
      setImage(null)
      setError(errorMessage)
      event.target.value = ''
      return
    }

    setImage(file)
    setSubmittedData(null)
    setError('')
  }

  async function handleSubmit(event) {
    event.preventDefault()

    if (!frontImage || !sideImage) {
      setSubmitError('정면과 측면 사진을 모두 선택해주세요.')
      return
    }

    const formData = new FormData()
    const jobId = crypto.randomUUID()

    formData.append('height', height)
    formData.append('weight', weight)
    formData.append('gender', gender)
    formData.append('job_id', jobId)

    if (waist) {
      formData.append('waist', waist)
    }

    formData.append('front_image', frontImage)
    formData.append('side_image', sideImage)

    setIsSubmitting(true)
    setJobProgress(0)
    setIsShirtVisible(true)
    setSubmittedData(null)
    setSubmitError('')
    setCurrentPage('avatar')

    window.scrollTo({
      top: 0,
      behavior: 'smooth',
    })

    let shouldPollProgress = true

    const progressTimer = window.setInterval(async () => {
      try {
        const progressResponse = await fetch(
          `http://127.0.0.1:8000/body-analysis/progress/${jobId}`,
        )

        if (!progressResponse.ok) {
          return
        }

        const progressResult = await progressResponse.json()

        if (
          shouldPollProgress &&
          Number.isFinite(progressResult.progress)
        ) {
          setJobProgress(progressResult.progress)
        }
      } catch (error) {
        console.debug('진행률 조회 대기 중:', error)
      }
    }, 500)

    try {
      const response = await fetch(
        'http://127.0.0.1:8000/body-analysis',
        {
          method: 'POST',
          body: formData
        }
      )

      const result = await response.json()

      if (!response.ok) {
        console.error('FastAPI 오류 응답:', result)
        throw new Error('등록 요청에 실패했습니다.')
      }

      console.log('FastAPI 응답:', result)
      setJobProgress(100)
      setSubmittedData(result)

    } catch (error) {
      console.error('API 호출 오류:', error)

      const errorMessage =
        error instanceof Error
          ? error.message
          : '알 수 없는 오류가 발생했습니다.'

      setSubmitError(errorMessage)
      setCurrentPage('registration')
      window.scrollTo({
        top: 0,
        behavior: 'smooth',
      })

    } finally {
      shouldPollProgress = false
      window.clearInterval(progressTimer)
      setIsSubmitting(false)
    }
  }

  function handleAvatarLoadError() {
    setSubmitError(
      '3D 아바타 파일을 불러오지 못했습니다. 다시 등록해주세요.',
    )

    setCurrentPage('registration')

    window.scrollTo({
      top: 0,
      behavior: 'smooth',
    })
  }

  const frontPoseQuality =
    submittedData?.images?.front?.pose_quality

  const sidePoseQuality =
    submittedData?.images?.side?.pose_quality

  const waistMeasurement =
    submittedData?.measurements?.waist

  const hipMeasurement =
    submittedData?.measurements?.hip

  const waistToHipRatio =
    submittedData?.measurements?.waist_to_hip_ratio
  const avatarPath = submittedData?.avatar?.avatar_url
  const avatarUrl = avatarPath ? `http://127.0.0.1:8000${avatarPath}`
    : null

  const avatarId = submittedData?.avatar?.avatar_id

  const shirtUrl = avatarId
    ? `http://127.0.0.1:8000/avatar/${avatarId}/garments/shirt`
    : null

  const avatarHeightCm = Number(
    submittedData?.avatar?.height_cm
      ?? submittedData?.body_info?.height,
  )

  const shirtScale = Number.isFinite(avatarHeightCm)
    ? avatarHeightCm / SHIRT_TEMPLATE_HEIGHT_CM
    : 1

  return (
    <main className="app">
      <PageNavigation
        currentPage={currentPage}
        onPageChange={setCurrentPage}
        avatarAvailable={
          isSubmitting || Boolean(submittedData)}
      />
      {currentPage === 'registration' && (
        <>
          <header className="hero">
            {submitError && (
              <div
                className="registration-error"
                role="alert"
              >
                <strong>처리 중 오류가 발생했습니다.</strong>
                <p>{submitError}</p>
              </div>
            )}
            <h1 className="eyebrow">3D Body analysis</h1>
            <h2>사진으로 아바타를 생성하고, 가상 환경에서 옷을 입어보세요.</h2>
            <p className="description">   정면과 측면 사진을 이용해 신체 비율을 분석하고
              3D 아바타를 생성합니다.</p>
          </header>

          <form
            className="analysis-form" onSubmit={handleSubmit}>
            <section className="form-section">
              <div className="section-heading">
                <p>STEP 1</p>
                <h2>기본 정보를 입력해주세요</h2>
              </div>

              <div className="body-form">
                <div className="form-grid">
                  <div className="field">
                    <label htmlFor="height">
                      키 <span>필수</span>
                    </label>

                    <div className="input-with-unit">
                      <input
                        id="height"
                        name="height"
                        type="number"
                        min="100"
                        max="230"
                        step="0.1"
                        placeholder="175"
                        value={height}
                        onChange={(event) => setHeight(event.target.value)}
                        required />
                      <span>cm</span>
                    </div>
                  </div>

                  <div className="field">
                    <label htmlFor="weight">
                      몸무게 <span>필수</span>
                    </label>

                    <div className="input-with-unit">
                      <input
                        id="weight"
                        name="weight"
                        type="number"
                        min="30"
                        max="250"
                        step="0.1"
                        placeholder="70"
                        value={weight}
                        onChange={(event) => setWeight(event.target.value)}
                        required />
                      <span>kg</span>
                    </div>
                  </div>
                  <div className="field">
                    <label htmlFor="waist">허리둘레</label>
                    <div className="input-with-unit">
                      <input
                        id="waist"
                        name="waist"
                        type="number"
                        min="40"
                        max="200"
                        step="0.1"
                        placeholder="선택 입력"
                        value={waist}
                        onChange={(event) => setWaist(event.target.value)}
                      />
                    </div>
                    <p className="field-hint">
                      알고 있다면 입력해주세요.
                    </p>

                  </div>

                  <div className="field">
                    <label>
                      성별 <span>필수</span>
                    </label>

                    <div className="gender-button-grid">
                      <label className="gender-option">
                        <input
                          type="radio"
                          name="gender"
                          value="male"
                          checked={gender === 'male'}
                          onChange={(event) => {
                            setGender(event.target.value)
                          }}
                          required
                        />

                        <span>남성</span>
                      </label>

                      <label className="gender-option">
                        <input
                          type="radio"
                          name="gender"
                          value="female"
                          checked={gender === 'female'}
                          onChange={(event) => {
                            setGender(event.target.value)
                          }}
                          required
                        />

                        <span>여성</span>
                      </label>
                    </div>
                  </div>
                </div>

              </div>
            </section>

            <section className="form-section">
              <div className="section-heading">
                <p>STEP 2</p>
                <h2>사진을 첨부해주세요</h2>

              </div>

              <div className="upload-grid">
                <div className="upload-field">
                  <label htmlFor="front-image">정면 사진 <span>필수</span></label>
                  <p className="upload-guide">카메라를 정면으로 바라보고 전신이 나오게 촬영해주세요.</p>
                  <input
                    id="front-image"
                    name="frontImage"
                    type="file"
                    accept="image/jpeg,image/png,image/webp"
                    aria-required="true"
                    onChange={(event) => {
                      handleImageChange(event, setFrontImage, setFrontImageError)
                    }}
                  />

                  {frontImageError && (
                    <p className="file-error" role="alert">
                      {frontImageError}
                    </p>
                  )}
                  {frontPreview && (
                    <PosePreview src={frontPreview} alt="선택한 정면 사진 미리보기" pose={submittedData?.images?.front?.pose} />
                  )}
                  <p className="file-name">
                    {frontImage ? frontImage.name : '선택된 파일이 없습니다.'}
                  </p>
                </div>

                <div className="upload-field">
                  <label htmlFor="side-image">측면 사진 <span>필수</span></label>
                  <p className="upload-guide">몸을 90도로 돌리고 전신이 나오게 촬영해주세요. 양팔을 앞으로 들어 허리를 가리지 않게 해주세요.</p>
                  <input
                    id="side-image"
                    name="sideImage"
                    type="file"
                    accept="image/jpeg,image/png,image/webp"
                    aria-required="true"
                    onChange={(event) => {
                      handleImageChange(
                        event,
                        setSideImage,
                        setSideImageError,
                      )
                    }}
                  />
                  {sideImageError && (
                    <p className="file-error" role="alert">
                      {sideImageError}
                    </p>
                  )}
                  {sidePreview && (
                    <PosePreview src={sidePreview} alt="선택한 측면 사진 미리보기" pose={submittedData?.images?.side?.pose} />
                  )}
                  <p className="file-name">
                    {sideImage
                      ? sideImage.name
                      : '선택된 파일이 없습니다.'}
                  </p>
                </div>

              </div>


              <button className="registration-button" type="submit"
                disabled={isSubmitting}
              >
                {isSubmitting ? '등록 중...' : '등록'}
              </button>
              {submitError && (
                <p className="submit-error" role="alert">
                  {submitError}
                </p>
              )}
            </section>

          </form>

        </>
      )}
      {currentPage === 'avatar' && (
        <section className="avatar-page">
          {isSubmitting && (
            <AvatarGenerationLoading progress={jobProgress} />
          )}

          {!isSubmitting && submitError && (
            <div className="avatar-generation-error">
              <h2>아바타를 생성하지 못했습니다</h2>
              <p>{submitError}</p>

              <button
                type="button"
                onClick={() => {
                  setCurrentPage('registration')
                }}
              >
                입력 화면으로 돌아가기
              </button>
            </div>
          )}



          {!isSubmitting && submittedData && (
            <>
              <p className="eyebrow">3D AVATAR</p>
              <h2>생성된 아바타를 확인해보세요.</h2>
              <div className="avatar-garment-controls">
                <button
                  type="button"
                  className="garment-toggle-button"
                  aria-pressed={isShirtVisible}
                  onClick={() => {
                    setIsShirtVisible((isVisible) => !isVisible)
                  }}
                >
                  {isShirtVisible ? '셔츠 벗기' : '셔츠 입기'}
                </button>
              </div>
              {avatarUrl && (
                <AvatarViewer
                  avatarUrl={avatarUrl}
                  garmentUrl={isShirtVisible ? shirtUrl : null}
                  garmentScale={shirtScale}
                  onLoadError={handleAvatarLoadError}
                />
              )}
              {
                !avatarUrl && (
                  <p className="avatar-result-error">아바타가 생성되지 않았습니다.</p>
                )
              }


              <div className="submitted-data" ref={resultRef}>
                <p>등록이 완료되었습니다</p>

                <ul>
                  <li>키: {submittedData.body_info.height}cm</li>
                  <li>몸무게: {submittedData.body_info.weight}kg</li>
                  <li>허리둘레: {' '}{submittedData.body_info.waist ? `${submittedData.body_info.waist}cm` : '입력하지 않음'}</li>

                  <li>정면 사진 품질: {' '}{submittedData.images.front.quality.is_acceptable ? '적합' : '확인 필요'}

                  </li>
                  {submittedData.images.front.quality.warnings.map(
                    (warning) => (
                      <li key={`front-${warning}`}>정면: {warning}</li>
                    )
                  )}
                  <li>
                    측면 사진 품질:{' '}
                    {submittedData.images.side.quality.is_acceptable
                      ? '적합'
                      : '확인 필요'}
                  </li>

                  {frontPoseQuality?.warnings?.map((warning) => (
                    <li
                      className="quality-warning"
                      key={`front-pose-${warning}`}
                    >
                      정면 자세: {warning}
                    </li>
                  ))}

                  {sidePoseQuality?.warnings?.map((warning) => (
                    <li
                      className="quality-warning"
                      key={`side-pose-${warning}`}
                    >
                      측면 자세: {warning}
                    </li>
                  ))}

                  {submittedData.images.side.quality.warnings.map(
                    (warning) => (
                      <li key={`side-${warning}`}>
                        측면: {warning}
                      </li>
                    ),
                  )}

                  {waistMeasurement && hipMeasurement &&
                    typeof waistToHipRatio === 'number' ? (
                    <>
                      <li>
                        추정 허리둘레:{' '}
                        {waistMeasurement
                          .estimated_circumference_cm
                          .toFixed(1)}
                        cm
                      </li>

                      <li>
                        추정 엉덩이둘레:{' '}
                        {hipMeasurement
                          .estimated_circumference_cm
                          .toFixed(1)}
                        cm
                      </li>

                      <li>
                        허리-엉덩이 비율:{' '}
                        {waistToHipRatio.toFixed(2)}
                      </li>
                    </>
                  ) : (
                    <li className="quality-warning">
                      촬영 자세를 수정한 후 다시 등록해주세요.
                    </li>
                  )}
                </ul>

              </div>
            </>
          )}
        </section>
      )}


    </main>
  )
}

export default App
