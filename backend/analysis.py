#!/usr/bin/env python3
"""微羽姿态分析：MediaPipe Pose 提取关键点，计算技术指标并给出建议。

支持高远球（clear）、杀球（smash）、正手发高远球（serve）三种技术。
用法: python analysis.py <video.mp4> [--hand right] [--technique clear] [--out DIR]
输出: report.json + annotated.mp4（骨架叠加）+ keyframes/*.jpg
"""
import argparse, json, math, os, subprocess, sys
import cv2
import mediapipe as mp

# MediaPipe Pose 33 点索引
L_SHOULDER, R_SHOULDER = 11, 12
L_ELBOW, R_ELBOW = 13, 14
L_WRIST, R_WRIST = 15, 16
L_HIP, R_HIP = 23, 24
L_KNEE, R_KNEE = 25, 26
L_ANKLE, R_ANKLE = 27, 28
NOSE = 0

CONNECTIONS = [(11,12),(11,13),(13,15),(12,14),(14,16),(11,23),(12,24),
               (23,24),(23,25),(25,27),(24,26),(26,28),(0,11),(0,12)]

def angle(a, b, c):
    """b 处夹角（度），a/b/c 为 (x,y)。"""
    v1 = (a[0]-b[0], a[1]-b[1]); v2 = (c[0]-b[0], c[1]-b[1])
    n1 = math.hypot(*v1); n2 = math.hypot(*v2)
    if n1 == 0 or n2 == 0: return None
    cos = max(-1, min(1, (v1[0]*v2[0]+v1[1]*v2[1])/(n1*n2)))
    return math.degrees(math.acos(cos))

def smooth(series, win=5):
    out = []
    for i in range(len(series)):
        vals = [v for v in series[max(0,i-win//2):i+win//2+1] if v is not None]
        out.append(sum(vals)/len(vals) if vals else None)
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--hand", choices=["right", "left"], default="right")
    ap.add_argument("--technique", choices=["clear", "smash", "serve"], default="clear")
    ap.add_argument("--out", default="output")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    os.makedirs(os.path.join(args.out, "keyframes"), exist_ok=True)

    if args.hand == "right":
        SH, EL, WR, HIP, KNEE, ANK = R_SHOULDER, R_ELBOW, R_WRIST, R_HIP, R_KNEE, R_ANKLE
        O_SH, O_HIP = L_SHOULDER, L_HIP
    else:
        SH, EL, WR, HIP, KNEE, ANK = L_SHOULDER, L_ELBOW, L_WRIST, L_HIP, L_KNEE, L_ANKLE
        O_SH, O_HIP = R_SHOULDER, R_HIP

    # 手机上传的视频可能画面横躺（旋转标记被浏览器转码剥掉，关键帧里人是侧躺的）。
    # 先抽样检测人体轴向：头-脚连线接近水平就把所有帧转正。
    cap = cv2.VideoCapture(args.video)
    fps = cap.get(cv2.CAP_PROP_FPS) or 25
    W = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)); H = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    auto_rotate = None
    probe_pose = mp.solutions.pose.Pose(static_image_mode=True, model_complexity=1,
                                        min_detection_confidence=0.5)
    horizontal = vertical = head_right = head_left = 0
    idx = 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        if idx % 10 == 0:
            res = probe_pose.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            if res.pose_landmarks:
                lm = res.pose_landmarks.landmark
                dx = lm[NOSE].x - (lm[L_ANKLE].x + lm[R_ANKLE].x) / 2
                dy = lm[NOSE].y - (lm[L_ANKLE].y + lm[R_ANKLE].y) / 2
                if abs(dx) > abs(dy) * 1.5:
                    horizontal += 1
                    if dx > 0:
                        head_right += 1
                    else:
                        head_left += 1
                elif abs(dy) > abs(dx) * 1.5:
                    vertical += 1
        idx += 1
    probe_pose.close()
    cap.release()
    if horizontal > vertical and horizontal >= 2:
        # 头在右侧 -> 逆时针转正；头在左侧 -> 顺时针转正
        auto_rotate = cv2.ROTATE_90_COUNTERCLOCKWISE if head_right >= head_left \
            else cv2.ROTATE_90_CLOCKWISE
        W, H = H, W
    cap = cv2.VideoCapture(args.video)
    writer = cv2.VideoWriter(os.path.join(args.out, "annotated.mp4"),
                             cv2.VideoWriter_fourcc(*"mp4v"), fps, (W, H))

    pose = mp.solutions.pose.Pose(static_image_mode=False, model_complexity=1,
                                  min_detection_confidence=0.5, min_tracking_confidence=0.5)
    frames = []          # 每帧关键点 (x,y,vis) 归一化坐标
    raw_frames = []
    idx = 0
    while True:
        ok, frame = cap.read()
        if not ok: break
        if auto_rotate is not None:
            frame = cv2.rotate(frame, auto_rotate)
        raw_frames.append(frame.copy())
        res = pose.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        if res.pose_landmarks:
            lm = res.pose_landmarks.landmark
            pts = [(p.x, p.y, p.visibility) for p in lm]
            frames.append(pts)
            for a, b in CONNECTIONS:
                pa = (int(pts[a][0]*W), int(pts[a][1]*H))
                pb = (int(pts[b][0]*W), int(pts[b][1]*H))
                cv2.line(frame, pa, pb, (0, 255, 170), 3)
            for (x, y, v) in pts:
                if v > 0.5:
                    cv2.circle(frame, (int(x*W), int(y*H)), 4, (0, 180, 255), -1)
        else:
            frames.append(None)
        writer.write(frame)
        idx += 1
    cap.release(); writer.release(); pose.close()

    detected = [f for f in frames if f]
    coverage = len(detected) / max(1, len(frames))

    # 持拍手腕高度（y 越小越高），平滑后找峰值=击球候选
    wrist_y = [f[WR][1] if f else None for f in frames]
    wrist_y_s = smooth(wrist_y, 5)
    # 找局部极小值（手腕最高点），间隔至少 0.8 秒，y<0.45 才算头顶击球
    # 手腕速度（归一化坐标/秒，平滑）
    wrist_x = [f[WR][0] if f else None for f in frames]
    wrist_x_s = smooth(wrist_x, 5)
    speed = [0.0] * len(frames)
    for i in range(1, len(frames)):
        if None not in (wrist_x_s[i], wrist_x_s[i-1], wrist_y_s[i], wrist_y_s[i-1]):
            speed[i] = math.hypot(wrist_x_s[i]-wrist_x_s[i-1],
                                  wrist_y_s[i]-wrist_y_s[i-1]) * fps
    speed_s = smooth(speed, 3)
    peaks = []
    min_gap = int(1.2 * fps)
    def is_contact(i):
        f = frames[i]
        if not f or wrist_y_s[i] is None or wrist_y_s[i] >= 0.45:
            return False
        ea = angle((f[SH][0], f[SH][1]), (f[EL][0], f[EL][1]), (f[WR][0], f[WR][1]))
        # 击球瞬间手臂基本伸直且手腕高于肩，排除引拍时的手腕高点误检
        if not (ea is not None and ea > 140 and f[WR][1] < f[SH][1]):
            return False
        # 真击球的共同特征，排除举手、准备姿势、走动等误检：
        win = int(0.25 * fps)
        neighbourhood = [wrist_y_s[j] for j in range(max(0, i-win), min(len(frames), i+win+1))
                         if wrist_y_s[j] is not None]
        if neighbourhood and wrist_y_s[i] > min(neighbourhood) + 0.01:
            return False  # 不是局部最高点
        speed_win = [speed_s[j] or 0 for j in range(max(0, i-int(0.3*fps)),
                                                    min(len(frames), i+int(0.3*fps)))]
        if not speed_win or max(speed_win) < 0.7:
            return False  # 挥拍速度太慢，不是击球
        pre = [frames[j] for j in range(max(0, i-int(0.8*fps)), i) if frames[j]]
        if pre and not any(fr[WR][1] > fr[SH][1] for fr in pre):
            return False  # 击球前手腕从未低于肩，没有引拍过程
        post_all = [frames[j][WR][1] for j in range(i, min(len(frames), i+int(0.8*fps))) if frames[j]]
        if not post_all or max(post_all) < f[SH][1]:
            return False  # 击球后手腕没有下放过肩，没有随挥
        if args.technique == "smash":
            # 杀球额外要求全身入镜；高远球击球时身体侧转，肩/髋投影本就变窄，不能用此门槛
            full_body = abs(f[L_SHOULDER][0] - f[R_SHOULDER][0]) > 0.09 \
                and abs(f[L_HIP][0] - f[R_HIP][0]) > 0.06
            if not full_body:
                return False
        if args.technique == "smash":
            # 杀球击球点应在身体前方且随挥下放过髋；
            # 正上方/靠后的头顶挥拍（高远球或后续动作误检）不算杀球
            post = [frames[j][WR][1] for j in range(i, min(len(frames), i + int(0.6 * fps))) if frames[j]]
            follow_down = bool(post) and max(post) > f[HIP][1]
            return abs(f[WR][0] - f[SH][0]) > 0.10 and follow_down
        return True
    if args.technique == "serve":
        # 正手发高远球：下手发球，击球点在腰部附近、手腕速度峰值
        def is_serve_contact(i):
            f = frames[i]
            if not f or speed_s[i] is None:
                return False
            ea = angle((f[SH][0], f[SH][1]), (f[EL][0], f[EL][1]), (f[WR][0], f[WR][1]))
            # 击球点在腰部附近（髋上下小范围）、手臂基本伸直、手腕向上挥动；
            # 排除随挥/头顶挥拍时手腕速度峰值造成的误检
            rising = i > 0 and wrist_y_s[i] is not None and wrist_y_s[i-1] is not None \
                and wrist_y_s[i] < wrist_y_s[i-1]
            return (f[HIP][1] - 0.08 < f[WR][1] < f[KNEE][1]
                    and ea is not None and ea > 135 and speed_s[i] > 0.8 and rising)
        order = sorted([i for i in range(len(frames)) if is_serve_contact(i)],
                       key=lambda i: -speed_s[i])
    else:
        order = sorted([i for i in range(len(frames)) if is_contact(i)],
                       key=lambda i: wrist_y_s[i])
    for i in order:
        if all(abs(i - p) >= min_gap for p in peaks):
            peaks.append(i)
    peaks.sort()

    strokes = []
    for n, p in enumerate(peaks):
        f = frames[p]
        if not f: continue
        def pt(i): return (f[i][0], f[i][1])
        elbow_angle = angle(pt(SH), pt(EL), pt(WR))
        knee_angle = angle(pt(HIP), pt(KNEE), pt(ANK))
        # 击球点相对头顶：手腕 y 与鼻子 y 差（归一化，负=高于头）
        wrist_above_head = round((f[NOSE][1] - f[WR][1]) * H)  # px
        # 身高估计：鼻子到脚踝像素
        body_px = abs(f[ANK][1] - f[NOSE][1]) * H or 1
        # 引拍最低肘角：击球前 1 秒内肘角最小值
        pre = range(max(0, p - int(fps)), p + 1)
        pre_angles = []
        for i in pre:
            if not frames[i]:
                continue
            if min(frames[i][SH][2], frames[i][EL][2], frames[i][WR][2]) < 0.5:
                continue
            a = angle((frames[i][SH][0], frames[i][SH][1]),
                      (frames[i][EL][0], frames[i][EL][1]),
                      (frames[i][WR][0], frames[i][WR][1]))
            if a is not None and a > 25:  # 过滤侧面遮挡造成的异常小角度
                pre_angles.append(a)
        pre_angles.sort()
        backswing_elbow = pre_angles[len(pre_angles)//10] if pre_angles else None
        # 随挥：击球后 0.6 秒内手腕最低点相对髋部
        post = range(p, min(len(frames), p + int(0.6 * fps)))
        post_y = [frames[i][WR][1] for i in post if frames[i]]
        follow_wrist_y = max(post_y) if post_y else None
        hip_y = f[HIP][1]
        # 转体：肩线与髋线水平投影宽度比（侧身时窄，正对时宽）
        shoulder_w = abs(f[L_SHOULDER][0] - f[R_SHOULDER][0])
        hip_w = abs(f[L_HIP][0] - f[R_HIP][0])

        strokes.append({
            "stroke": n + 1,
            "contact_time_s": round(p / fps, 2),
            "contact_frame": p,
            "wrist_above_head_px": wrist_above_head,
            "wrist_above_head_ratio": round(wrist_above_head / body_px, 3),
            "elbow_angle_at_contact_deg": round(elbow_angle) if elbow_angle else None,
            "backswing_min_elbow_deg": round(backswing_elbow) if backswing_elbow else None,
            "knee_angle_at_contact_deg": round(knee_angle) if knee_angle else None,
            "follow_through_below_hip": bool(follow_wrist_y and follow_wrist_y > hip_y),
            "wrist_speed_peak": round(max([speed_s[i] or 0 for i in range(max(0,p-int(0.3*fps)), min(len(frames), p+int(0.3*fps)))]), 2),
            "trunk_lean_deg": round(math.degrees(math.atan2(
                abs((f[L_SHOULDER][0]+f[R_SHOULDER][0])/2 - (f[L_HIP][0]+f[R_HIP][0])/2),
                abs((f[L_HIP][1]+f[R_HIP][1])/2 - (f[L_SHOULDER][1]+f[R_SHOULDER][1])/2) or 0.001))),
            "contact_front_offset_ratio": round(abs(f[WR][0]-f[SH][0]) * W / body_px, 3),
            "contact_height_vs_hip_ratio": round((f[HIP][1]-f[WR][1]) * H / body_px, 3),
            "follow_through_up": bool(post_y and min(post_y) < f[WR][1] - 0.05),
            "shoulder_width_norm": round(shoulder_w, 3),
            "hip_width_norm": round(hip_w, 3),
        })
        # 关键帧：引拍(击球前0.4s)、击球、随挥(后0.4s)
        for label, fi in [("backswing", max(0, p - int(0.4*fps))),
                          ("contact", p),
                          ("follow", min(len(raw_frames)-1, p + int(0.4*fps)))]:
            img = raw_frames[fi].copy()
            ff = frames[fi]
            if ff:
                for a, b in CONNECTIONS:
                    cv2.line(img, (int(ff[a][0]*W), int(ff[a][1]*H)),
                             (int(ff[b][0]*W), int(ff[b][1]*H)), (0, 255, 170), 3)
                for (x, y, v) in ff:
                    if v > 0.5:
                        cv2.circle(img, (int(x*W), int(y*H)), 5, (0, 180, 255), -1)
            cv2.imwrite(os.path.join(args.out, "keyframes",
                                     f"stroke{n+1}_{label}.jpg"), img)

    # 规则建议（每条对应指标，按技术区分）
    advice = []
    for s in strokes:
        ea = s["elbow_angle_at_contact_deg"]
        if args.technique == "serve":
            ch = s["contact_height_vs_hip_ratio"]
            if ch > 0.12:
                advice.append(f"第{s['stroke']}拍击球点偏高（高于髋部约身高的{ch:.0%}），正手发高远球击球点应在腰部以下，注意规则与发力。")
            elif ch < -0.18:
                advice.append(f"第{s['stroke']}拍击球点偏低（低于髋部约身高的{-ch:.0%}），球容易发不远，击球点提到腰部附近。")
            else:
                advice.append(f"第{s['stroke']}拍击球点高度合适（腰部附近）。")
            if ea is not None and ea < 140:
                advice.append(f"第{s['stroke']}拍击球瞬间肘部弯曲较多（{ea}°），伸臂送球能让球飞得更高更远。")
            elif ea is not None:
                advice.append(f"第{s['stroke']}拍击球瞬间手臂伸展不错（肘角{ea}°）。")
            if s["wrist_speed_peak"] < 0.7:
                advice.append(f"第{s['stroke']}拍挥拍速度偏慢（手腕峰值速度{s['wrist_speed_peak']}），发高远球需要快速挥拍把球送到后场。")
            else:
                advice.append(f"第{s['stroke']}拍挥拍速度不错（手腕峰值速度{s['wrist_speed_peak']}）。")
            if not s["follow_through_up"]:
                advice.append(f"第{s['stroke']}拍随挥不充分，击球后手臂应继续向上送向左肩方向。")
            else:
                advice.append(f"第{s['stroke']}拍随挥充分，手臂上送明显。")
        elif args.technique == "smash":
            if s["wrist_above_head_ratio"] < 0.15:
                advice.append(f"第{s['stroke']}拍击球点偏低（手腕仅高于头顶约身高的{s['wrist_above_head_ratio']:.0%}），杀球要在最高点迎球，角度才尖。")
            else:
                advice.append(f"第{s['stroke']}拍击球点高度不错（手腕高于头顶约身高的{s['wrist_above_head_ratio']:.0%}）。")
            if s["contact_front_offset_ratio"] < 0.12:
                advice.append(f"第{s['stroke']}拍击球点太靠后（在身体正上方），杀球击球点应略在身体前方。")
            else:
                advice.append(f"第{s['stroke']}拍击球点在身体前方，利于下压。")
            if s["wrist_speed_peak"] < 0.9:
                advice.append(f"第{s['stroke']}拍挥拍速度偏慢（手腕峰值速度{s['wrist_speed_peak']}），注意转体、顶肘和手腕闪动发力。")
            else:
                advice.append(f"第{s['stroke']}拍挥拍速度不错（手腕峰值速度{s['wrist_speed_peak']}）。")
            if s["trunk_lean_deg"] < 8:
                advice.append(f"第{s['stroke']}拍躯干前倾不足（{s['trunk_lean_deg']}°），杀球时收腹前倾能增加下压角度。")
            else:
                advice.append(f"第{s['stroke']}拍躯干前倾明显（{s['trunk_lean_deg']}°），下压意识好。")
            if not s["follow_through_below_hip"]:
                advice.append(f"第{s['stroke']}拍随挥不完整，击球后手腕应自然下放到髋部以下。")
        else:
            if s["wrist_above_head_ratio"] < 0.15:
                advice.append(f"第{s['stroke']}拍击球点偏低（手腕仅高于头顶约身高的{s['wrist_above_head_ratio']:.0%}），尽量在最高点迎球。")
            else:
                advice.append(f"第{s['stroke']}拍击球点高度不错（手腕高于头顶约身高的{s['wrist_above_head_ratio']:.0%}）。")
            if ea is not None and ea < 150:
                advice.append(f"第{s['stroke']}拍击球瞬间肘部未伸直（{ea}°），发力链没有完全送出去，注意顶肘伸臂。")
            elif ea is not None:
                advice.append(f"第{s['stroke']}拍击球瞬间手臂伸展充分（肘角{ea}°）。")
            if not s["follow_through_below_hip"]:
                advice.append(f"第{s['stroke']}拍随挥不完整，击球后手腕没有自然下放到髋部以下。")
            else:
                advice.append(f"第{s['stroke']}拍随挥完整，手腕自然下放过髋。")

    report = {
        "video": os.path.basename(args.video),
        "fps": fps, "frames": len(frames),
        "pose_coverage": round(coverage, 3),
        "hand": args.hand,
        "technique": args.technique,
        "strokes_detected": len(strokes),
        "strokes": strokes,
        "advice": advice,
    }
    with open(os.path.join(args.out, "report.json"), "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=2)
    print(json.dumps(report, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
