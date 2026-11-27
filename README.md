# 성민수 · AI & Software Portfolio

[포트폴리오 사이트 보기](https://himmelmin.github.io/Portfolio_minsu/)

카메라로 현장의 정보를 읽고 실제 움직임으로 연결하는 과정을 담은 성민수의 포트폴리오입니다. 도서 라벨 인식, 드론 제어, AutoCar 3G 실차·가상 주행으로 이어지는 프로젝트를 소개합니다. 각 상세 페이지에는 담당 역할과 구현 내용, 확인한 결과, 다음 과제를 구분해 적었습니다.

| 프로젝트 | 구현·진행 내용 | 확인 범위 |
| --- | --- | --- |
| [도서 라벨 탐지와 청구기호 OCR](https://himmelmin.github.io/Portfolio_minsu/library-detection.html) | 2026.11.05 · 팀 7명 · 라벨 탐지와 OCR 담당 | 서가 사진 67장·라벨 주석 421개. 학습 중 검증에 사용한 21장의 탐지 mAP50은 0.916, mAP50–95는 0.682. OCR 정답 비교와 독립 최종 테스트는 아직 없음 |
| [드론 객체 추적 제어](https://himmelmin.github.io/Portfolio_minsu/drone-tracking.html) | 팀 4명 · 객체 탐지와 드론 제어 담당 | YOLOv3-tiny 탐지 결과를 Tello 좌우 이동 명령에 연결. 추적 정확도와 비행 안정성은 정량 평가 전 |
| [AutoCar 3G 자율주행](https://himmelmin.github.io/Portfolio_minsu/robot-vehicle.html) | 2026.09.21 · 팀 6명 · Ubuntu·Webots·MuJoCo 환경 구성, 실차 연결·주행 테스트 | 무선 연결·키보드 주행·LiDAR 입력과 간단한 실차 주행 확인. MuJoCo A→B 이동은 진행 중. 카메라·센서 확장과 차량 3대 강화학습 실험은 향후 계획 |

## 구성

- `index.html`: 포트폴리오 메인 페이지
- `library-detection.html`, `drone-tracking.html`, `robot-vehicle.html`: 프로젝트 상세 페이지
- `code/autocar_drive.py`: AutoCar 3G 실차 자율주행 테스트에 사용한 Python 코드
- `assets/`: 실제 탐지 결과 이미지와 실차 주행 영상 등

사이트는 정적 HTML/CSS/JavaScript로 구성되며 GitHub Pages로 배포됩니다. 메인 화면의 AutoCar 3G 영상과 도서 탐지 이미지는 실제 자료이고, 드론 그래픽은 개념 이미지로 표시했습니다.
