import {useState} from 'react'
import './App.css'

function App(){

  const [height, setHeight] = useState('187')
  const [weight, setWeight] = useState('84')
  const [waist, setWaist] = useState('82')

  return (
    <main className="app">
      <header className = "hero">
        <h1 className="eyebrow">3D Body generator</h1>
        <h2>사진으로 아바타를 생성하고, 가상 환경에서 옷을 입어보세요.</h2>
        <p className="description">   정면과 측면 사진을 이용해 신체 비율을 분석하고
        3D 아바타를 생성합니다.</p>
      </header>

      <section className="form-section">
        <div className = "section-heading">
          <p>STEP 1</p>
          <h2>기본 정보를 입력해주세요</h2>
        </div>

        <form className="body-form">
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
                 onChange={(event)=> setHeight(event.target.value)}
                 required/>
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
                  onChange={(event)=>setWeight(event.target.value)}
                  required/>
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
                onChange={(event)=>setWaist(event.target.value)}
                />  
              </div>
              <p className="field-hint">
                  알고 있다면 입력해주세요.
              </p>
              
            </div>
            <button className="next-button" type="button">
              사진 등록하기
            </button>
          </div>

          <div className="form-debug">
            <p>현재 입력값</p>
            <ul>
              <li>키: {height || '입력하지않음'}cm</li>
              <li>몸무게: {weight || '입력하지않음'}kg</li>
              <li>허리둘레: {waist || '입력하지않음'}cm</li>
            </ul>
          </div>
         
        </form>
      </section>
    </main>
  )
}

export default App