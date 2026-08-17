import { useState, useEffect, useRef } from 'react'
import './App.css'

function App() {

  const [height, setHeight] = useState('187')
  const [weight, setWeight] = useState('84')
  const [waist, setWaist] = useState('82')

  const [submittedData, setSubmittedData] = useState(null)

  const [frontImage, setFrontImage] = useState(null)
  const [sideImage, setSideImage] = useState(null)

  const resultRef = useRef(null)

  useEffect(() => {
    if (submittedData && resultRef.current) {
      resultRef.current.scrollIntoView({
        behavior: 'smooth',
        block: 'start',
      })
    }
  }, [submittedData])

  function handleSubmit(event) {
    event.preventDefault()
    const registrationData = {
      height: Number(height),
      weight: Number(weight),
      waist: waist ? Number(waist) : null,
      frontImage,
      sideImage,
    }

    setSubmittedData(registrationData)

    console.log('등록 정보:', registrationData)
  }
  return (
    <main className="app">
      <header className="hero">
        <h1 className="eyebrow">3D Body generator</h1>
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
                onChange={(event) => {
                  const file = event.target.files?.[0] ?? null
                  setFrontImage(file)
                }}
                required />
              <p className="file-name">
                {frontImage ? frontImage.name : '선택된 파일이 없습니다.'}
              </p>
            </div>
            <div className="upload-field">
              <label htmlFor="front-image">측면 사진 <span>필수</span></label>
              <p className="upload-guide">몸을 90도로 돌리고 전신이 나오게 촬영해주세요.</p>
              <input
                id="side-image"
                name="sideImage"
                type="file"
                accept="image/jpeg,image/png,image/webp"
                onChange={(event) => {
                  const file = event.target.files?.[0] ?? null
                  setSideImage(file)
                }}
                required />
              <p className="file-name">
                {sideImage
                  ? sideImage.name
                  : '선택된 파일이 없습니다.'}
              </p>
            </div>

          </div>


          <button className="registration-button" type="submit">
            등록
          </button>
        </section>

      </form>



      {submittedData && (
        <div className="submitted-data" ref={resultRef}>
          <p>등록이 완료되었습니다</p>

          <ul>
            <li>키: {submittedData.height}cm</li>
            <li>몸무게: {submittedData.weight}kg</li>
            <li>허리둘레: {' '}{submittedData.waist ? `${submittedData.waist}cm` : '입력하지 않음'}</li>
            <li>정면 사진: {submittedData.frontImage.name}</li>
            <li>측면 사진: {submittedData.sideImage.name}</li>
          </ul>
        </div>
      )}


    </main>
  )
}

export default App