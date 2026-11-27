#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Hanback AutoCar 3G 자율주행 (카메라 + 라이다만 사용, pop 라이브러리, ROS 불필요)

실행:
  python3 autocar_drive.py            # 자율주행
  python3 autocar_drive.py --diag     # 진단 모드: 모터는 움직이지 않고 센서 인식만 확인 (+이미지 저장)
  python3 autocar_drive.py --save     # 자율주행 + 1초마다 디버그 이미지 저장

디버그 이미지는 ~/autocar_debug/ 에 저장됩니다.
  lidar_view.jpg  : 위에서 본 라이다 지도 (차량 앞 = 위쪽). 노란 점 = 인식된 장애물
  camera_view.jpg : 카메라 화면 + 차선/바닥 아닌 영역(빨강) 표시

[판단 방식]
 1) 라이다: 최근 여러 스캔을 시간적으로 투표해서(노이즈 제거, 가는 물체는 유지) 장애물 점을 만들고,
            -40°~+40° 방향 후보마다 차폭 복도 안의 여유 거리를 계산해 최선의 방향 선택
 2) 카메라: 차선이 보이면 원하는 방향으로 사용 + 바닥 색(그림자에 강하게) 학습 후
            바닥이 아닌 영역을 가상 장애물로 추가
 3) 막힘: 정지 -> 후진(코를 비어 있는 쪽으로 돌리며) -> 비어 있는 쪽 선호하며 전진 -> 복귀
 4) 안전: 센서 끊김 시 정지, 후진 시 뒤쪽 확인, Ctrl+C 시 정지

내부 방향 규칙: + = 오른쪽, - = 왼쪽 (실제 조향이 반대면 STEER_SIGN = -1.0)
"""
import math
import os
import sys
import threading
import time
from collections import deque

import cv2
import numpy as np

# =====================================================================
# 설정값 (처음엔 속도를 낮게, 바퀴를 띄우고 시험)
# =====================================================================
MAX_SPEED = 20          # 직진 속도 (예제 forward(20) 기준)
MIN_SPEED = 12          # 감속/회피 시 속도 (너무 낮으면 모터가 안 돌 수 있음)
REVERSE_SPEED = 15      # 후진 속도
STEER_GAIN = 1.3        # 차선 오차 -> 원하는 방향 게인
STEER_SMOOTH = 0.5      # 조향 스무딩 (0~1)
STEER_SIGN = 1.0        # 좌우가 반대로 돌면 -1.0

# ----- 차체 치수 (직접 줄자로 재서 맞추세요: 인식 정확도에 가장 중요) -----
CAR_WIDTH = 0.25        # m, 차량 폭
CAR_LENGTH = 0.35       # m, 앞 범퍼 ~ 뒤 범퍼 길이
LIDAR_FRONT_OFFSET = 0.15   # m, 라이다 중심에서 앞 범퍼까지 거리 (앞쪽이 +)
LIDAR_RIGHT_OFFSET = 0.0    # m, 라이다가 차 중심선보다 오른쪽이면 +

# ----- 라이다 -----
LIDAR_OFFSET_DEG = 0.0  # 라이다 0도가 차 정면이 아니면 보정
LIDAR_CW = True         # 각도가 시계방향 증가(RPLIDAR 기본). 좌우가 반대면 False
LIDAR_BLIND_DEG = []    # 차체/기둥에 가려지는 각도 무시, 예: [(150, 210)]  (정면 0°, 오른쪽 +)
LIDAR_MIN_QUALITY = 1   # 이 품질 미만의 점은 버림
RANGE_MIN, RANGE_MAX = 0.12, 12.0
LIDAR_SCANS = 3         # 투표에 쓰는 최근 스캔 수
CELL = 0.05             # m, 투표 격자 크기

# ----- 방향 후보 / 판단 거리 -----
MAX_HEADING_DEG = 40.0  # 조향 1.0 = 이 각도
HEADING_STEP = 5.0
CORRIDOR_MARGIN = 0.05  # m, 차폭/2 에 더하는 여유
LOOKAHEAD = 1.8         # m
SLOW_DIST = 1.2         # m, 선택한 방향의 여유가 이 이하면 감속 시작
BLOCK_DIST = 0.50       # m, 모든 방향의 여유가 이 이하면 "막힘"
CLEAR_DIST = 0.80       # m, 후진 중 어느 방향이든 이만큼 비면 후진 종료
REAR_STOP_DIST = 0.25   # m, 뒤쪽이 이보다 가까우면 후진 중지
MIN_POINTS = 1          # 투표를 거친 점이므로 1개면 충분
BLOCK_CONFIRM = 2       # 연속 N회 막힘이어야 후진 시작
W_DESIRED = 0.5         # 원하는 방향 유지 가중치
W_PREV = 0.15           # 직전 방향 유지 가중치 (떨림 방지)

# ----- 후진/회피 동작 -----
BACKUP_MIN_TIME = 0.5   # s
BACKUP_MAX_TIME = 1.5   # s
TURN_HOLD_TIME = 1.2    # s
TURN_BIAS = 0.6         # 후진 후 선호 방향 세기 (0~1)

# ----- 카메라: 차선 -----
CAM_W, CAM_H = 640, 360
ROI_TOP_RATIO = 0.55
LANE_WHITE_S_MAX = 60   # 흰색: 채도 이하
LANE_WHITE_V_MIN = 180  # 흰색: 밝기 이상 (조명이 어두우면 낮추세요)
LANE_YELLOW_LOW = (15, 80, 100)
LANE_YELLOW_HIGH = (40, 255, 255)

# ----- 카메라: 바닥 아닌 것(장애물) -----
USE_CAMERA_OBSTACLE = True
CAM_HFOV_DEG = 100.0    # 카메라 가로 시야각 (방향 <-> 화면 열 매핑용, 대략값)
CAM_COLS = 5
CAM_BAND_TOP = 0.65     # 바닥 장애물 검사 영역 시작 높이 (화면 비율)
CAM_BLOCK_RATIO = 0.30  # 열의 이 비율 이상이 '바닥 아님'이면 막힘
CAM_OBS_DIST = 0.60     # m, 카메라가 본 장애물을 이 거리에 있는 것으로 취급
CAM_MIN_THR = 28.0      # Lab 색 거리 최소 임계값
LAB_WEIGHT = np.array([0.4, 1.0, 1.0], dtype=np.float32)   # 밝기(L)는 낮게 -> 그림자에 강함
FLOOR_UNIFORM_MAX = 35.0    # 학습 패치가 이보다 불균일하면 학습 건너뜀
FLOOR_LEARN_FRONT = 1.2     # m, 라이다 전방이 이만큼 비었을 때만 학습
FLOOR_WARMUP = 10
ALL_BLOCKED_RESET = 10      # 모든 열이 연속 N프레임 막히면 바닥 모델 초기화

SENSOR_TIMEOUT = 0.7    # s
LOOP_HZ = 15.0
SHOW_DEBUG = False      # 모니터/NoMachine 접속 시 True
PRINT_STATUS = True
DEBUG_DIR = os.path.expanduser("~/autocar_debug")

HALF_CORRIDOR = CAR_WIDTH / 2.0 + CORRIDOR_MARGIN
CANDIDATES = np.arange(-MAX_HEADING_DEG, MAX_HEADING_DEG + 1e-6, HEADING_STEP)


# =====================================================================
# 하드웨어 어댑터 (키트 예제 방식)
# =====================================================================
class AutoCar(object):
    def __init__(self):
        from pop.driving import Driving
        self.car = Driving()

    def _steer(self, steer):
        self.car.steering = float(np.clip(steer * STEER_SIGN, -1.0, 1.0))

    def drive(self, speed, steer):
        self._steer(steer)
        if speed <= 0:
            self.car.stop()
        else:
            self.car.forward(int(speed))

    def reverse(self, speed, steer):
        self._steer(steer)
        self.car.backward(int(speed))

    def stop(self):
        try:
            self.car.stop()
            self.car.steering = 0
        except Exception as e:
            print("정지 오류:", repr(e))


def open_camera():
    pipeline = (
        "nvarguscamerasrc sensor-id=0 ! "
        "video/x-raw(memory:NVMM), "
        "width=(int)1280, height=(int)720, "
        "format=(string)NV12, framerate=(fraction)30/1 ! "
        "nvvidconv ! "
        "video/x-raw, format=(string)BGRx ! "
        "videoconvert ! "
        "video/x-raw, format=(string)BGR ! "
        "appsink drop=true max-buffers=1 sync=false"
    )
    cap = cv2.VideoCapture(pipeline, cv2.CAP_GSTREAMER)
    if not cap.isOpened():
        raise RuntimeError("카메라를 열 수 없습니다. (다른 프로그램이 카메라를 쓰고 있지 않은지 확인)")
    return cap


def grab_frame(cap):
    ret, image = cap.read()
    if not ret or image is None:
        return None
    image = cv2.rotate(image, cv2.ROTATE_180)
    return cv2.resize(image, (CAM_W, CAM_H))


# =====================================================================
# 라이다 스레드 (시간적 투표 + 차량 좌표계 변환)
# =====================================================================
def robust_min(values):
    if len(values) < MIN_POINTS:
        return float("inf")
    return float(np.sort(values)[MIN_POINTS - 1])


def to_cells(x, y):
    ix = np.floor(x / CELL).astype(np.int64) + 1000
    iy = np.floor(y / CELL).astype(np.int64) + 1000
    return np.unique(ix * 4096 + iy)


class LidarReader(threading.Thread):
    def __init__(self):
        threading.Thread.__init__(self)
        self.daemon = True
        self.running = True
        self.lock = threading.Lock()
        self.scans = deque(maxlen=LIDAR_SCANS)
        self.x = np.zeros(0)       # 차량 좌표: 앞 범퍼 기준 앞쪽 +
        self.y = np.zeros(0)       # 차량 중심선 기준 오른쪽 +
        self.rear = float("inf")   # 뒤 범퍼 기준 뒤쪽 거리
        self.stamp = 0.0
        self.lidar = None

    def run(self):
        from pop import LiDAR
        self.lidar = LiDAR.Rplidar()
        self.lidar.startMotor()
        time.sleep(2)
        while self.running:
            try:
                vec = np.asarray(self.lidar.getVectors(degree=True, quality=True))
            except Exception as e:
                print("라이다 읽기 오류:", repr(e))
                time.sleep(0.1)
                continue
            if vec.ndim != 2 or vec.shape[1] < 3 or len(vec) == 0:
                time.sleep(0.05)
                continue

            ang = vec[:, 0].astype(np.float64)
            dist = vec[:, 1].astype(np.float64) / 1000.0
            qual = vec[:, 2].astype(np.float64)
            ok = (np.isfinite(ang) & np.isfinite(dist) & np.isfinite(qual)
                  & (dist >= RANGE_MIN) & (dist <= RANGE_MAX) & (qual >= LIDAR_MIN_QUALITY))
            ang, dist = ang[ok], dist[ok]

            a = (ang - LIDAR_OFFSET_DEG + 180.0) % 360.0 - 180.0   # 0=정면, +=오른쪽
            if not LIDAR_CW:
                a = -a
            keep = np.ones(len(a), dtype=bool)
            for lo, hi in LIDAR_BLIND_DEG:
                lo = (lo + 180.0) % 360.0 - 180.0
                hi = (hi + 180.0) % 360.0 - 180.0
                if lo <= hi:
                    keep &= ~((a >= lo) & (a <= hi))
                else:
                    keep &= ~((a >= lo) | (a <= hi))
            a, dist = a[keep], dist[keep]

            rad = np.radians(a)
            self.scans.append(to_cells(dist * np.cos(rad), dist * np.sin(rad)))

            # 최근 스캔에서 2번 이상 나타난 칸만 장애물로 인정 (스캔이 3개 미만이면 1번)
            allk = np.concatenate(list(self.scans))
            need = 2 if len(self.scans) >= 3 else 1
            uk, cnt = np.unique(allk, return_counts=True)
            uk = uk[cnt >= need]
            xl = ((uk // 4096) - 1000 + 0.5) * CELL
            yl = ((uk % 4096) - 1000 + 0.5) * CELL

            # 차량 좌표계로 변환 + 차체 위의 점 제거
            xc = xl - LIDAR_FRONT_OFFSET
            yc = yl - LIDAR_RIGHT_OFFSET
            body = ((xc >= -CAR_LENGTH) & (xc <= 0.0) & (np.abs(yc) <= CAR_WIDTH / 2.0 + 0.03))
            xc, yc = xc[~body], yc[~body]
            rear = robust_min(-xc[(np.abs(yc) <= HALF_CORRIDOR) & (xc < -CAR_LENGTH)] - CAR_LENGTH)

            with self.lock:
                self.x, self.y, self.rear = xc, yc, rear
                self.stamp = time.time()

    def snapshot(self):
        with self.lock:
            return self.x, self.y, self.rear, time.time() - self.stamp

    def close(self):
        self.running = False
        try:
            if self.lidar is not None:
                self.lidar.stopMotor()
        except Exception as e:
            print("라이다 정지 오류:", repr(e))


# =====================================================================
# 카메라: 차선 + 바닥 아닌 영역
# =====================================================================
class CameraObstacle(object):
    """차 바로 앞 바닥 색을 학습하고, 바닥이 아닌 영역을 열별로 판단 (시간 평활 + 히스테리시스)"""

    def __init__(self):
        self.mean = None
        self.thr = CAM_MIN_THR
        self.count = 0
        self.ratio = np.zeros(CAM_COLS)
        self.blocked = [False] * CAM_COLS
        self.all_blocked_frames = 0

    @property
    def ready(self):
        return self.mean is not None and self.count >= FLOOR_WARMUP

    def reset(self):
        self.__init__()

    def learn(self, ref_lab):
        pix = ref_lab.reshape(-1, 3).astype(np.float32)
        m = np.median(pix, axis=0)
        d = np.linalg.norm((pix - m) * LAB_WEIGHT, axis=1)
        p90 = float(np.percentile(d, 90))
        if p90 > FLOOR_UNIFORM_MAX:
            return                       # 차선/물체가 섞여 불균일 -> 학습하지 않음
        thr = max(CAM_MIN_THR, p90 * 1.8)
        if self.mean is None:
            self.mean, self.thr = m, thr
        else:
            self.mean = 0.95 * self.mean + 0.05 * m
            self.thr = 0.95 * self.thr + 0.05 * thr
        self.count += 1

    def update_columns(self, new_ratio):
        self.ratio = 0.5 * self.ratio + 0.5 * new_ratio
        for i in range(CAM_COLS):
            if self.ratio[i] > CAM_BLOCK_RATIO:
                self.blocked[i] = True
            elif self.ratio[i] < CAM_BLOCK_RATIO * 0.6:
                self.blocked[i] = False
        if all(self.blocked):
            self.all_blocked_frames += 1
        else:
            self.all_blocked_frames = 0


def process_frame(frame, cobs, learn_ok):
    """반환: lane_err(-1~1), lane_found, cam_cols(리스트[bool] 또는 None), 디버그 이미지"""
    h, w = frame.shape[:2]

    # ---------- 차선 ----------
    roi_top = int(h * ROI_TOP_RATIO)
    roi = frame[roi_top:h, :]
    hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
    white = cv2.inRange(hsv, np.array([0, 0, LANE_WHITE_V_MIN]),
                        np.array([180, LANE_WHITE_S_MAX, 255]))
    yellow = cv2.inRange(hsv, np.array(LANE_YELLOW_LOW), np.array(LANE_YELLOW_HIGH))
    lane_mask = cv2.bitwise_or(white, yellow)
    lane_mask = cv2.morphologyEx(lane_mask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    lane_mask = cv2.morphologyEx(lane_mask, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))

    rh, rw = lane_mask.shape[:2]
    _, xs = np.nonzero(lane_mask[int(rh * 0.5):rh, :])
    err, found = 0.0, False
    if len(xs) > 200:
        mid = rw // 2
        lx, rx = xs[xs < mid], xs[xs >= mid]
        center = None
        if len(lx) > 100 and len(rx) > 100:
            center = (lx.mean() + rx.mean()) / 2.0
        elif len(lx) > 100:
            center = lx.mean() + rw * 0.30
        elif len(rx) > 100:
            center = rx.mean() - rw * 0.30
        if center is not None:
            found = True
            err = float(np.clip((center - rw / 2.0) / (rw / 2.0), -1.0, 1.0))

    # ---------- 바닥 아닌 영역 ----------
    cols, obs = None, None
    if USE_CAMERA_OBSTACLE:
        lab = cv2.cvtColor(cv2.GaussianBlur(frame, (5, 5), 0), cv2.COLOR_BGR2LAB)
        if learn_ok:
            cobs.learn(lab[int(h * 0.88):h, int(w * 0.35):int(w * 0.65)])
        if cobs.ready:
            y0 = int(h * CAM_BAND_TOP)
            diff = (lab[y0:h, :].astype(np.float32) - cobs.mean) * LAB_WEIGHT
            obs = (np.linalg.norm(diff, axis=2) > cobs.thr).astype(np.uint8) * 255
            lane_sub = lane_mask[max(0, y0 - roi_top):, :]
            if lane_sub.shape[0] == obs.shape[0]:
                obs[cv2.dilate(lane_sub, np.ones((5, 5), np.uint8)) > 0] = 0   # 차선은 장애물 아님
            obs = cv2.morphologyEx(obs, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
            edges = np.linspace(0, w, CAM_COLS + 1).astype(int)
            new_ratio = np.array([obs[:, edges[i]:edges[i + 1]].mean() / 255.0
                                  for i in range(CAM_COLS)])
            cobs.update_columns(new_ratio)
            cols = list(cobs.blocked)
            if cobs.all_blocked_frames >= ALL_BLOCKED_RESET:
                print("카메라: 모든 영역이 장애물로 보임 -> 바닥 색 다시 학습")
                cobs.reset()
                cols = None

    debug = frame.copy()
    if obs is not None:
        y0 = int(h * CAM_BAND_TOP)
        debug[y0:h, :][obs > 0] = (0, 0, 255)
    lane_vis = np.zeros_like(frame[roi_top:h, :])
    lane_vis[lane_mask > 0] = (0, 255, 0)
    debug[roi_top:h, :] = cv2.addWeighted(debug[roi_top:h, :], 0.6, lane_vis, 0.4, 0)
    cv2.putText(debug, "lane=%s err=%.2f cols=%s floor=%s"
                % (found, err, cols, "ok" if cobs.ready else "learning"),
                (5, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 255, 0), 1)
    return err, found, cols, debug


def heading_to_col(theta_deg):
    half = math.tan(math.radians(CAM_HFOV_DEG / 2.0))
    pos = 0.5 + math.tan(math.radians(theta_deg)) / (2.0 * half)
    return int(np.clip(int(pos * CAM_COLS), 0, CAM_COLS - 1))


# =====================================================================
# 방향 계획
# =====================================================================
def plan_heading(x, y, desired_deg, prev_deg, cam_cols):
    frees = np.empty(len(CANDIDATES))
    for i, th in enumerate(CANDIDATES):
        r = math.radians(th)
        c, s = math.cos(r), math.sin(r)
        along = x * c + y * s
        perp = -x * s + y * c
        m = (along > 0.01) & (np.abs(perp) <= HALF_CORRIDOR)
        free = min(robust_min(along[m]), LOOKAHEAD)
        if cam_cols is not None and cam_cols[heading_to_col(th)]:
            free = min(free, CAM_OBS_DIST)
        frees[i] = free

    score = (frees / LOOKAHEAD
             - W_DESIRED * np.abs(CANDIDATES - desired_deg) / MAX_HEADING_DEG
             - W_PREV * np.abs(CANDIDATES - prev_deg) / MAX_HEADING_DEG)
    idx = int(np.argmax(score))
    return float(CANDIDATES[idx]), float(frees[idx]), frees


# =====================================================================
# 디버그 이미지 / 진단 출력
# =====================================================================
def render_topdown(x, y, best_deg, frees):
    S, ppm = 600, 120
    img = np.full((S, S, 3), 30, np.uint8)
    ox, oy = S // 2, S - 90          # 앞 범퍼 위치

    def px(xm, ym):
        return int(ox + ym * ppm), int(oy - xm * ppm)

    for r in (0.5, 1.0, 1.5, 2.0, 3.0):
        cv2.circle(img, (ox, oy), int(r * ppm), (70, 70, 70), 1)
        cv2.putText(img, "%.1fm" % r, (ox + 3, oy - int(r * ppm)), cv2.FONT_HERSHEY_SIMPLEX,
                    0.35, (120, 120, 120), 1)
    # 후보 방향별 여유 거리
    for th, fr in zip(CANDIDATES, frees):
        r = math.radians(th)
        cv2.line(img, px(0, 0), px(fr * math.cos(r), fr * math.sin(r)), (90, 90, 40), 1)
    # 선택 방향의 차폭 복도
    r = math.radians(best_deg)
    c, s = math.cos(r), math.sin(r)
    pts = []
    for al, pe in ((0, -HALF_CORRIDOR), (LOOKAHEAD, -HALF_CORRIDOR),
                   (LOOKAHEAD, HALF_CORRIDOR), (0, HALF_CORRIDOR)):
        pts.append(px(al * c - pe * s, al * s + pe * c))
    cv2.polylines(img, [np.array(pts, np.int32)], True, (0, 200, 0), 1)
    # 차체
    body = [px(0, -CAR_WIDTH / 2), px(0, CAR_WIDTH / 2),
            px(-CAR_LENGTH, CAR_WIDTH / 2), px(-CAR_LENGTH, -CAR_WIDTH / 2)]
    cv2.polylines(img, [np.array(body, np.int32)], True, (255, 255, 255), 2)
    for xi, yi in zip(x, y):
        cv2.circle(img, px(xi, yi), 2, (0, 255, 255), -1)
    cv2.putText(img, "best=%+.0f deg  (up = front)" % best_deg, (8, 18),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
    return img


def save_debug(frame_dbg, x, y, best_deg, frees):
    try:
        os.makedirs(DEBUG_DIR, exist_ok=True)
        cv2.imwrite(os.path.join(DEBUG_DIR, "lidar_view.jpg"), render_topdown(x, y, best_deg, frees))
        if frame_dbg is not None:
            cv2.imwrite(os.path.join(DEBUG_DIR, "camera_view.jpg"), frame_dbg)
    except Exception as e:
        print("디버그 저장 실패:", repr(e))


def sector_report(x, y, rear):
    ang = np.degrees(np.arctan2(y, x))
    dist = np.hypot(x, y)
    parts = []
    for lo in range(-90, 90, 30):
        m = (ang >= lo) & (ang < lo + 30) & (x > 0)
        parts.append("%+d~%+d°:%s" % (lo, lo + 30, ("%.2f" % dist[m].min()) if m.any() else " -- "))
    parts.append("뒤:%s" % (("%.2f" % rear) if np.isfinite(rear) else " -- "))
    return "  ".join(parts)


# =====================================================================
# 메인 루프 (상태: DRIVE -> BACKUP -> TURN -> DRIVE)
# =====================================================================
def main():
    diag = "--diag" in sys.argv
    save = "--save" in sys.argv or diag

    car = None if diag else AutoCar()
    cam = open_camera()
    lidar = LidarReader()
    lidar.start()
    cobs = CameraObstacle()

    prev_steer = 0.0
    prev_heading = 0.0
    desired_prev = 0.0
    last_img_ok = 0.0
    lane_err, lane_found, cam_cols, dbg = 0.0, False, None, None
    period = 1.0 / (5.0 if diag else LOOP_HZ)

    state = "DRIVE"
    state_t = time.time()
    turn_dir = 0.0
    blocked_count = 0
    last_print = 0.0
    last_save = 0.0
    front_free = float("inf")

    print("진단 모드 (모터 정지, Ctrl+C 종료)" if diag else "자율주행 시작 (Ctrl+C 로 정지)")
    try:
        while True:
            t0 = time.time()

            x, y, rear, scan_age = lidar.snapshot()

            learn_ok = (state == "DRIVE" and scan_age < SENSOR_TIMEOUT and len(x) > 0
                        and front_free > FLOOR_LEARN_FRONT and abs(prev_steer) < 0.4)
            frame = grab_frame(cam)
            if frame is not None:
                lane_err, lane_found, cam_cols, dbg = process_frame(frame, cobs, learn_ok)
                last_img_ok = time.time()
                if SHOW_DEBUG:
                    cv2.imshow("autocar", dbg)
                    cv2.waitKey(1)
            img_age = time.time() - last_img_ok

            if scan_age > SENSOR_TIMEOUT or img_age > SENSOR_TIMEOUT:
                if car:
                    car.stop()
                print("센서 데이터 없음 (lidar %.1fs, camera %.1fs) -> 정지" % (scan_age, img_age))
                time.sleep(0.3)
                continue

            now = time.time()
            elapsed = now - state_t

            if lane_found:
                desired = float(np.clip(STEER_GAIN * lane_err, -1.0, 1.0)) * MAX_HEADING_DEG
            else:
                desired = desired_prev * 0.9
            desired_prev = desired
            if state == "TURN":
                desired = turn_dir * TURN_BIAS * MAX_HEADING_DEG

            best_deg, best_free, frees = plan_heading(x, y, desired, prev_heading, cam_cols)
            front_free = float(frees[int(np.argmin(np.abs(CANDIDATES)))])
            left_mean = float(frees[CANDIDATES < 0].mean())
            right_mean = float(frees[CANDIDATES > 0].mean())
            free_dir = -1.0 if left_mean >= right_mean else 1.0
            max_free = float(frees.max())

            if save and now - last_save > 1.0:
                last_save = now
                save_debug(dbg, x, y, best_deg, frees)

            if diag:
                print(sector_report(x, y, rear))
                print("  front=%.2f best=%+.0f°(%.2f) lane=%s cam=%s floor=%s  [이미지: %s]"
                      % (front_free, best_deg, best_free, lane_found, cam_cols,
                         "ok" if cobs.ready else "학습중", DEBUG_DIR))
                time.sleep(max(0.0, period - (time.time() - t0)))
                continue

            if PRINT_STATUS and now - last_print > 0.5:
                last_print = now
                print("[%s] front=%.2f best=%+.0f°(%.2f) L=%.2f R=%.2f rear=%.2f lane=%s cam=%s"
                      % (state, front_free, best_deg, best_free, left_mean, right_mean, rear,
                         lane_found, cam_cols))

            if state in ("DRIVE", "TURN"):
                blocked_count = blocked_count + 1 if max_free < BLOCK_DIST else 0

                if blocked_count >= BLOCK_CONFIRM:
                    car.stop()
                    if rear < REAR_STOP_DIST:
                        if now - last_print > 0.4:
                            print("앞뒤 모두 막힘 -> 정지 대기")
                        time.sleep(period)
                        continue
                    time.sleep(0.2)
                    turn_dir = free_dir
                    state, state_t = "BACKUP", time.time()
                    blocked_count = 0
                    print("앞이 막힘 -> 후진, 이후 %s쪽을 선호" % ("오른" if turn_dir > 0 else "왼"))
                    continue

                if state == "TURN" and elapsed >= TURN_HOLD_TIME:
                    state, state_t = "DRIVE", time.time()
                    print("회피 완료 -> 일반 주행 복귀")

                ratio = float(np.clip((best_free - BLOCK_DIST) / (SLOW_DIST - BLOCK_DIST), 0.0, 1.0))
                speed = MIN_SPEED + (MAX_SPEED - MIN_SPEED) * ratio
                steer = best_deg / MAX_HEADING_DEG
                speed = max(MIN_SPEED, speed * (1.0 - 0.3 * abs(steer)))
                if best_free < BLOCK_DIST * 0.8:
                    speed = 0                   # 가야 할 방향도 너무 가까우면 일단 정지

                steer = float(np.clip(steer, -1.0, 1.0))
                steer = STEER_SMOOTH * prev_steer + (1.0 - STEER_SMOOTH) * steer
                prev_steer = steer
                prev_heading = best_deg
                car.drive(speed, steer)

            elif state == "BACKUP":
                done = ((max_free >= CLEAR_DIST and elapsed >= BACKUP_MIN_TIME)
                        or elapsed >= BACKUP_MAX_TIME
                        or rear < REAR_STOP_DIST)
                if done:
                    car.stop()
                    time.sleep(0.2)
                    prev_steer = 0.0
                    prev_heading = 0.0
                    state, state_t = "TURN", time.time()
                    if rear < REAR_STOP_DIST:
                        print("뒤쪽이 가까워 후진 중지 (%.2fm)" % rear)
                else:
                    car.reverse(REVERSE_SPEED, -turn_dir)   # 후진은 반대로 조향해야 코가 돈다

            dt = time.time() - t0
            if dt < period:
                time.sleep(period - dt)

    except KeyboardInterrupt:
        print("\n사용자가 중단했습니다.")
    finally:
        if car:
            car.stop()
        lidar.close()
        cam.release()
        if SHOW_DEBUG:
            cv2.destroyAllWindows()
        print("종료")


if __name__ == "__main__":
    sys.exit(main())