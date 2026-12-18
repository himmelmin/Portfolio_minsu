# 성민수 · AI & Robotics Developer Portfolio

<a href="https://himmelmin.github.io/Portfolio_minsu/" target="_blank" rel="noopener noreferrer">포트폴리오 사이트 보기</a>

새 탭에서 열려면 저장소 오른쪽 **About**의 웹사이트 링크를 클릭하세요.

카메라로 현장의 정보를 읽고 실제 움직임으로 연결하는 과정을 담은 성민수의 포트폴리오입니다. 도서 라벨 인식, 드론 제어, AutoCar 3G 실차·가상 주행과 손동작 탐지 키오스크 프로젝트를 소개합니다. 각 상세 페이지에는 담당 역할과 구현 내용, 확인한 결과, 다음 목표를 구분해 적었습니다. 메인 페이지는 다크 네이비 기반으로 개인 소개, 실제 사용 기술, 프로젝트, 실험, 수상·교육 기록을 구성했습니다.

| 프로젝트 | 구현·진행 내용 | 확인 범위 |
| --- | --- | --- |
| [도서 라벨 탐지와 청구기호 OCR](https://himmelmin.github.io/Portfolio_minsu/library-detection.html) | 2026.11.05 · 팀 7명 · 라벨 탐지와 OCR 담당 | 서가 사진 67장·라벨 주석 421개. 학습 중 검증에 사용한 21장의 탐지 mAP50은 0.916, mAP50–95는 0.682. OCR 정답 비교와 독립 최종 테스트는 아직 없음 |
| [드론 객체 추적 제어](https://himmelmin.github.io/Portfolio_minsu/drone-tracking.html) | 팀 4명 · 객체 탐지와 드론 제어 담당 | YOLOv3-tiny 탐지 결과를 Tello 좌우 이동 명령에 연결. 추적 정확도와 비행 안정성은 정량 평가 전 |
| [AutoCar 3G 자율주행](https://himmelmin.github.io/Portfolio_minsu/robot-vehicle.html) | 2026.09.21 · 팀 6명 · 실차 연결·주행 테스트, Webots 초기 구동 확인 | 현재 MuJoCo를 주 시뮬레이션 환경으로 사용하며 A→B 이동을 실험 중. 카메라·센서 확장과 차량 3대 강화학습 실험은 향후 계획 |
| [Motion Search Kiosk](https://himmelmin.github.io/Portfolio_minsu/motion-search-kiosk.html?rev=kiosk-demo-1) | 2인 팀 · 성민수 담당: HaGRID 손동작 데이터, YOLO26n·YOLO26s 학습·평가 | 두 모델 각 50 epoch 학습. HaGRID 독립 테스트 mAP50 0.9981·0.9966. [팀 웹 체험판](https://jangjunwon-dev.github.io/motion_search_kiosk/) 공개, 실제 웹캠 사용성은 별도 검토 중 |

## 구성

- `index.html`: 포트폴리오 메인 페이지
- `library-detection.html`, `drone-tracking.html`, `robot-vehicle.html`, `motion-search-kiosk.html`: 프로젝트 상세 페이지
- `code/autocar_drive.py`: AutoCar 3G 실차 자율주행 테스트에 사용한 Python 코드
- `assets/`: 실제 탐지 결과 이미지와 실차 주행 영상 등
- `renewal.css`, `renewal.js`: 새 디자인, 프로젝트 필터, 테마 전환, 메인 페이지 한국어·영어 전환, 이미지 확대
- `favicon.svg`: 사이트 아이콘

사이트는 정적 HTML/CSS/JavaScript로 구성되며 GitHub Pages로 배포됩니다. 메인 화면의 AutoCar 3G 영상과 도서 탐지 이미지는 실제 자료이고, 드론 그래픽은 개념 이미지로 표시했습니다.

## 콘텐츠 관리

- 프로젝트를 추가할 때는 `index.html`의 프로젝트 카드에 `data-category`를 설정하고 실제 자료가 있는 상세 페이지를 연결합니다. 기존 카드는 분야별 필터에 사용됩니다.
- 상세 페이지에는 팀 성과와 본인 역할, 검증 결과와 다음 목표를 구분합니다. 완료되지 않은 실험은 `진행 중`으로 표시합니다.
- Motion Search Kiosk의 모델 학습·평가 수치는 [공개 실험 기록](https://github.com/himmelmin/motion_search_kiosk/blob/main/models/README.md)을 근거로 표시했습니다. 키오스크 웹 화면은 팀원의 담당이며, 데이터셋 테스트 점수를 실제 웹캠 성공률로 해석하지 않습니다.
- 영어 전환은 현재 메인 페이지의 주요 콘텐츠에 적용됩니다. 프로젝트 상세 페이지의 전체 영어 번역은 별도 검수 후 추가해야 합니다.
- 추가 연구 실험, 이메일 주소, 이력서 PDF, 프로필 사진은 현재 공개 자료에서 확인되지 않아 표시하지 않았습니다. 공개 가능한 근거 자료가 확보되면 추가할 수 있습니다.
- 저장소 루트의 `index.html`과 상대 경로 자산을 GitHub Pages의 `main` 브랜치 루트에서 제공합니다. 저장소 Settings → Pages에서 배포 소스를 확인할 수 있습니다.
