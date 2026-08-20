# 3D Vision Body Analysis

정면·측면 사진과 신체 정보를 이용해 신체 치수를 추정하고, 개인 체형의 3D 아바타와 물리 기반 가상 의상을 생성하는 프로젝트입니다.

## 기술 스택

- Frontend: React, Vite
- Backend: FastAPI, Python 3.12
- Vision: OpenCV, MediaPipe Pose Landmarker 0.10.35
- 3D: SMPL-X, Three.js, React Three Fiber
- Garment: Blender Cloth·Collision

## 현재까지 구현된 내용

- 키·몸무게·허리둘레 입력과 정면·측면 사진 업로드
- 이미지 형식·용량 검증, 미리보기, 로딩·오류 처리
- React에서 FormData로 FastAPI `/body-analysis` API 호출
- OpenCV 이미지 디코딩, 분석용 리사이즈, 밝기·선명도·방향 검사
- MediaPipe로 정면·측면 관절 33개와 신체 실루엣 마스크 추출
- 프리뷰 위에 관절점, 스켈레톤, 허리 측정선 표시
- 실루엣 경계와 실제 키로 사진별 `cm/px` 비율 계산
- 가슴·허리·엉덩이 둘레와 팔·다리·상체 길이 추정
- 입력 성별·키·측정값으로 SMPL-X 체형 최적화 및 GLB 생성
- 생성 진행률 표시와 아바타 페이지 이동·복귀 지원
- Three.js 기반 아바타 회전·확대 및 셔츠 입기·벗기 지원
- 개인 아바타의 대응 정점에 셔츠를 배치한 뒤 Blender Cloth 실행
- 목·어깨 Pin과 Collision으로 셔츠의 처짐·몸 관통 방지
- 메시가 비정상적으로 늘어나면 마지막 안정 프레임을 GLB로 저장

## 실행

```bash
# Backend
cd backend
source .venv/bin/activate
fastapi dev app/main.py

# Frontend
cd frontend
npm run dev
```

## 촬영 기준

- `0.5x` 초광각 대신 `1x` 카메라를 사용합니다.
- 정면은 팔을 몸에서 약간 벌리고 측면은 팔이 몸통을 가리지 않게 합니다.
- 몸에 붙는 옷을 입고 카메라 높이·거리·각도를 두 사진에서 같게 유지합니다.

## 다음 스텝

1. 다양한 성별·키·체형에서 셔츠 관통과 늘어짐 테스트
2. 목·어깨 Pin 범위와 Cloth 강성을 체형별로 보정
3. 셔츠의 사이즈·재질·색상 선택 기능 추가
4. 여러 의상 템플릿을 관리하는 의상 목록 API 추가
5. 물리 시뮬레이션 프레임을 프론트에서 재생하는 기능 검토
6. 실측 데이터로 신체 치수와 SMPL-X 체형 오차 보정
