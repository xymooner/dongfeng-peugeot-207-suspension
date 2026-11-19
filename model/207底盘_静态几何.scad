// 东风标致 207 两厢 1.4 • 悬架几何 v0.1
// Copyright 2026 xymooner • SPDX-License-Identifier: CC-BY-4.0
// https://github.com/xymooner/dongfeng-peugeot-207-suspension
// https://creativecommons.org/licenses/by/4.0/
// 修改下列参数，按 F5 预览。坐标 X 朝前，Y 朝左，Z 朝上，单位 mm / °。
// LF/RF/LR/RR 表示左前、右前、左后、右后。S 为塔顶手量点，U 为支柱运动学上支点。
// 轮胎为名义圆环包络。杆件直径只用于识别构件，几何与适配结论均限于本车参考。
// 由同目录的几何输入.tsv 生成，编辑本文件不会回写到测量数据或 Python 仿真。

/* [车辆与硬点参数] */
// 轴距 (mm)
wheelbase = 2450;
// 前轮距 (mm)
front_track = 1440;
// 后轮距 (mm)
rear_track = 1430;
// 前胎宽 (mm)
front_tyre_width = 205;
// 后胎宽估值 (mm)
rear_tyre_width = 195;
// 前轮圈直径 (mm)
front_rim_diameter = 406.4;
// 后轮圈直径估值 (mm)
rear_rim_diameter = 381;
// 前胎扁平比
front_aspect_ratio = 0.5;
// 后胎扁平比估值
rear_aspect_ratio = 0.55;
// 前名义压缩量 (mm)
front_static_deflection = 5.7;
// 后名义压缩量 (mm)
rear_static_deflection = 0;
// 左前外倾 (°)
lf_camber = -0.83;
// 右前外倾 (°)
rf_camber = -0.65;
// 左前前束 (°)
lf_toe = -0.39;
// 右前前束 (°)
rf_toe = -0.45;
// 后桥照片工况
rear_photo_case = 0;
// 后外倾参考 (°)
rear_reference_camber = -1;
// 后单轮前束参考 (°)
rear_reference_toe = 0.25;
// 照片左后外倾 (°)
lr_photo_camber = -5.95;
// 照片右后外倾 (°)
rr_photo_camber = -1.8;
// 照片左后前束 (°)
lr_photo_toe = -8.08;
// 照片右后前束 (°)
rr_photo_toe = -0.06;
// 塔顶中心跨距参考 (mm)
tower_span = 1160;
// 塔顶相对轮心高度 (mm)
strut_top_above_hub = 415;
// 前拉杆内球头相对轮心高度 (mm)
inner_tie_rod_above_hub = -7;
// 左S相对轮心高度 (mm)
lf_measured_top_above_hub = 435;
// 右S相对轮心高度 (mm)
rf_measured_top_above_hub = 480;
// 塔顶纵向偏置 (mm)
strut_top_x = -28;
// 球心内缩 (mm)
ball_joint_inset = 77;
// 球心低于轮心 (mm)
ball_joint_below_hub = 68;
// 球心纵向偏置 (mm)
ball_joint_x = 8;
// 支柱夹口内缩 (mm)
strut_clamp_inset = 75;
// 夹口高于轮心 (mm)
strut_clamp_above_hub = 68;
// 夹口纵向偏置 (mm)
strut_clamp_x = -9;
// 内衬套纵向投影参考 (mm)
bushing_longitudinal_span = 241.5;
// 球销至内衬套横向投影参考 (mm)
ball_to_bushing_lateral_span = 311.5;
// 前内铰点纵向 (mm)
front_bushing_x = 70;
// 前内铰点横向补偿 (mm)
front_bushing_y_correction = 8;
// 前内铰点低于轮心 (mm)
front_bushing_below_hub = 62;
// 后内铰点低于轮心 (mm)
rear_bushing_below_hub = 55;
// 后摆臂枢轴前移 (mm)
rear_pivot_forward = 275;
// 后枢轴内缩 (mm)
rear_pivot_inset = 141;
// 后枢轴高于轮心 (mm)
rear_pivot_above_hub = 32;
// 后轮端内缩 (mm)
rear_hub_inset = 71;
// 轴线标尺 (mm)
wheel_axis_marker_length = 100;

/* [Hidden] */
$fn = 72;

// Align a cylinder's local Z axis with a direction in vehicle coordinates.
module along_axis(origin, direction) {
    length = norm(direction);
    assert(length > 0, "Zero-length axis");
    translate(origin)
        rotate([0, atan2(norm([direction.x, direction.y]), direction.z),
                atan2(direction.y, direction.x)])
            children();
}

module rod(start, end, diameter, shade) {
    color(shade)
        along_axis(start, end - start)
            cylinder(h = norm(end - start), d = diameter);
}

module tyre(centre, axis_marker, outer_diameter, inner_diameter, width) {
    assert(width > 0 && outer_diameter > inner_diameter && inner_diameter > 0);
    color("#475D69")
        along_axis(centre, axis_marker - centre)
            difference() {
                cylinder(h = width, d = outer_diameter, center = true);
                cylinder(h = width + 2, d = inner_diameter, center = true);
            }
}

// 硬点构造方程［X, Y, Z］
LF_C = [
    0,
    (front_track / 2),
    ((front_rim_diameter + 2 * front_tyre_width * front_aspect_ratio) / 2 - front_static_deflection)
];
LF_N = [
    0 + wheel_axis_marker_length * sin(lf_toe) * cos(lf_camber),
    (front_track / 2) + wheel_axis_marker_length * cos(lf_toe) * cos(lf_camber),
    ((front_rim_diameter + 2 * front_tyre_width * front_aspect_ratio) / 2 - front_static_deflection) - wheel_axis_marker_length * sin(lf_camber)
];
LF_B = [
    ball_joint_x,
    (front_track / 2) - ball_joint_inset,
    ((front_rim_diameter + 2 * front_tyre_width * front_aspect_ratio) / 2 - front_static_deflection) - ball_joint_below_hub
];
LF_U = [
    strut_top_x,
    tower_span / 2,
    ((front_rim_diameter + 2 * front_tyre_width * front_aspect_ratio) / 2 - front_static_deflection) + strut_top_above_hub
];
LF_S = [
    strut_top_x,
    tower_span / 2,
    ((front_rim_diameter + 2 * front_tyre_width * front_aspect_ratio) / 2 - front_static_deflection) + lf_measured_top_above_hub
];
LF_K = [
    strut_clamp_x,
    (front_track / 2) - strut_clamp_inset,
    ((front_rim_diameter + 2 * front_tyre_width * front_aspect_ratio) / 2 - front_static_deflection) + strut_clamp_above_hub
];
LF_A = [
    front_bushing_x,
    (front_track / 2) - ball_joint_inset - ball_to_bushing_lateral_span + front_bushing_y_correction,
    ((front_rim_diameter + 2 * front_tyre_width * front_aspect_ratio) / 2 - front_static_deflection) - front_bushing_below_hub
];
LF_P = [
    front_bushing_x - bushing_longitudinal_span,
    (front_track / 2) - ball_joint_inset - ball_to_bushing_lateral_span,
    ((front_rim_diameter + 2 * front_tyre_width * front_aspect_ratio) / 2 - front_static_deflection) - rear_bushing_below_hub
];
LF_I = [
    -126,
    306,
    ((front_rim_diameter + 2 * front_tyre_width * front_aspect_ratio) / 2 - front_static_deflection) + inner_tie_rod_above_hub
];
LF_T = [
    -102,
    (front_track / 2) - 70,
    ((front_rim_diameter + 2 * front_tyre_width * front_aspect_ratio) / 2 - front_static_deflection) - 7
];
RF_C = [
    0,
    (-1 * ((front_track / 2))),
    ((front_rim_diameter + 2 * front_tyre_width * front_aspect_ratio) / 2 - front_static_deflection)
];
RF_N = [
    0 + wheel_axis_marker_length * sin(rf_toe) * cos(rf_camber),
    (-1 * ((front_track / 2) + wheel_axis_marker_length * cos(rf_toe) * cos(rf_camber))),
    ((front_rim_diameter + 2 * front_tyre_width * front_aspect_ratio) / 2 - front_static_deflection) - wheel_axis_marker_length * sin(rf_camber)
];
RF_B = [
    ball_joint_x,
    (-1 * ((front_track / 2) - ball_joint_inset)),
    ((front_rim_diameter + 2 * front_tyre_width * front_aspect_ratio) / 2 - front_static_deflection) - ball_joint_below_hub
];
RF_U = [
    strut_top_x,
    (-1 * (tower_span / 2)),
    ((front_rim_diameter + 2 * front_tyre_width * front_aspect_ratio) / 2 - front_static_deflection) + strut_top_above_hub
];
RF_S = [
    strut_top_x,
    (-1 * (tower_span / 2)),
    ((front_rim_diameter + 2 * front_tyre_width * front_aspect_ratio) / 2 - front_static_deflection) + rf_measured_top_above_hub
];
RF_K = [
    strut_clamp_x,
    (-1 * ((front_track / 2) - strut_clamp_inset)),
    ((front_rim_diameter + 2 * front_tyre_width * front_aspect_ratio) / 2 - front_static_deflection) + strut_clamp_above_hub
];
RF_A = [
    front_bushing_x,
    (-1 * ((front_track / 2) - ball_joint_inset - ball_to_bushing_lateral_span + front_bushing_y_correction)),
    ((front_rim_diameter + 2 * front_tyre_width * front_aspect_ratio) / 2 - front_static_deflection) - front_bushing_below_hub
];
RF_P = [
    front_bushing_x - bushing_longitudinal_span,
    (-1 * ((front_track / 2) - ball_joint_inset - ball_to_bushing_lateral_span)),
    ((front_rim_diameter + 2 * front_tyre_width * front_aspect_ratio) / 2 - front_static_deflection) - rear_bushing_below_hub
];
RF_I = [
    -126,
    (-1 * (306)),
    ((front_rim_diameter + 2 * front_tyre_width * front_aspect_ratio) / 2 - front_static_deflection) + inner_tie_rod_above_hub
];
RF_T = [
    -102,
    (-1 * ((front_track / 2) - 70)),
    ((front_rim_diameter + 2 * front_tyre_width * front_aspect_ratio) / 2 - front_static_deflection) - 7
];
LR_C = [
    (-1 * wheelbase),
    (rear_track / 2),
    ((rear_rim_diameter + 2 * rear_tyre_width * rear_aspect_ratio) / 2 - rear_static_deflection)
];
LR_N = [
    (-1 * wheelbase) + wheel_axis_marker_length * sin((rear_reference_toe + rear_photo_case * (lr_photo_toe - rear_reference_toe))) * cos((rear_reference_camber + rear_photo_case * (lr_photo_camber - rear_reference_camber))),
    (rear_track / 2) + wheel_axis_marker_length * cos((rear_reference_toe + rear_photo_case * (lr_photo_toe - rear_reference_toe))) * cos((rear_reference_camber + rear_photo_case * (lr_photo_camber - rear_reference_camber))),
    ((rear_rim_diameter + 2 * rear_tyre_width * rear_aspect_ratio) / 2 - rear_static_deflection) - wheel_axis_marker_length * sin((rear_reference_camber + rear_photo_case * (lr_photo_camber - rear_reference_camber)))
];
LR_P = [
    (-1 * wheelbase) + rear_pivot_forward,
    (rear_track / 2) - rear_pivot_inset,
    ((rear_rim_diameter + 2 * rear_tyre_width * rear_aspect_ratio) / 2 - rear_static_deflection) + rear_pivot_above_hub
];
LR_H = [
    (-1 * wheelbase),
    (rear_track / 2) - rear_hub_inset,
    ((rear_rim_diameter + 2 * rear_tyre_width * rear_aspect_ratio) / 2 - rear_static_deflection)
];
LR_D = [
    (-1 * wheelbase) + 68,
    (rear_track / 2) - 118,
    ((rear_rim_diameter + 2 * rear_tyre_width * rear_aspect_ratio) / 2 - rear_static_deflection) - 44
];
LR_U = [
    (-1 * wheelbase) + 351,
    (rear_track / 2) - 153,
    ((rear_rim_diameter + 2 * rear_tyre_width * rear_aspect_ratio) / 2 - rear_static_deflection) + 94
];
LR_J = [
    (-1 * wheelbase) + rear_pivot_forward + 34,
    (rear_track / 2) - rear_pivot_inset,
    ((rear_rim_diameter + 2 * rear_tyre_width * rear_aspect_ratio) / 2 - rear_static_deflection) + rear_pivot_above_hub + 28
];
LR_V = [
    (-1 * wheelbase) + rear_pivot_forward - 36,
    (rear_track / 2) - rear_pivot_inset,
    ((rear_rim_diameter + 2 * rear_tyre_width * rear_aspect_ratio) / 2 - rear_static_deflection) + rear_pivot_above_hub + 25
];
RR_C = [
    (-1 * wheelbase),
    (-1 * ((rear_track / 2))),
    ((rear_rim_diameter + 2 * rear_tyre_width * rear_aspect_ratio) / 2 - rear_static_deflection)
];
RR_N = [
    (-1 * wheelbase) + wheel_axis_marker_length * sin((rear_reference_toe + rear_photo_case * (rr_photo_toe - rear_reference_toe))) * cos((rear_reference_camber + rear_photo_case * (rr_photo_camber - rear_reference_camber))),
    (-1 * ((rear_track / 2) + wheel_axis_marker_length * cos((rear_reference_toe + rear_photo_case * (rr_photo_toe - rear_reference_toe))) * cos((rear_reference_camber + rear_photo_case * (rr_photo_camber - rear_reference_camber))))),
    ((rear_rim_diameter + 2 * rear_tyre_width * rear_aspect_ratio) / 2 - rear_static_deflection) - wheel_axis_marker_length * sin((rear_reference_camber + rear_photo_case * (rr_photo_camber - rear_reference_camber)))
];
RR_P = [
    (-1 * wheelbase) + rear_pivot_forward,
    (-1 * ((rear_track / 2) - rear_pivot_inset)),
    ((rear_rim_diameter + 2 * rear_tyre_width * rear_aspect_ratio) / 2 - rear_static_deflection) + rear_pivot_above_hub
];
RR_H = [
    (-1 * wheelbase),
    (-1 * ((rear_track / 2) - rear_hub_inset)),
    ((rear_rim_diameter + 2 * rear_tyre_width * rear_aspect_ratio) / 2 - rear_static_deflection)
];
RR_D = [
    (-1 * wheelbase) + 68,
    (-1 * ((rear_track / 2) - 118)),
    ((rear_rim_diameter + 2 * rear_tyre_width * rear_aspect_ratio) / 2 - rear_static_deflection) - 44
];
RR_U = [
    (-1 * wheelbase) + 351,
    (-1 * ((rear_track / 2) - 153)),
    ((rear_rim_diameter + 2 * rear_tyre_width * rear_aspect_ratio) / 2 - rear_static_deflection) + 94
];
RR_J = [
    (-1 * wheelbase) + rear_pivot_forward + 34,
    (-1 * ((rear_track / 2) - rear_pivot_inset)),
    ((rear_rim_diameter + 2 * rear_tyre_width * rear_aspect_ratio) / 2 - rear_static_deflection) + rear_pivot_above_hub + 28
];
RR_V = [
    (-1 * wheelbase) + rear_pivot_forward - 36,
    (-1 * ((rear_track / 2) - rear_pivot_inset)),
    ((rear_rim_diameter + 2 * rear_tyre_width * rear_aspect_ratio) / 2 - rear_static_deflection) + rear_pivot_above_hub + 25
];

// 悬架杆件及四轮包络
rod(LF_A, LF_B, 21, "#246D82"); // 左前下摆臂前支
rod(LF_P, LF_B, 23, "#246D82"); // 左前下摆臂后支
rod(LF_B, LF_K, 33, "#687B87"); // 左前转向节主段
rod(LF_B, LF_C, 26, "#687B87"); // 左前球销至轮毂
rod(LF_C, LF_K, 26, "#687B87"); // 左前轮毂至夹口
rod(LF_K, LF_U, 45, "#D37543"); // 左前麦弗逊支柱
rod(LF_I, LF_T, 14, "#2E927F"); // 左前转向拉杆
rod(LF_T, LF_C, 21, "#687B87"); // 左前转向节臂
rod(RF_A, RF_B, 21, "#246D82"); // 右前下摆臂前支
rod(RF_P, RF_B, 23, "#246D82"); // 右前下摆臂后支
rod(RF_B, RF_K, 33, "#687B87"); // 右前转向节主段
rod(RF_B, RF_C, 26, "#687B87"); // 右前球销至轮毂
rod(RF_C, RF_K, 26, "#687B87"); // 右前轮毂至夹口
rod(RF_K, RF_U, 45, "#D37543"); // 右前麦弗逊支柱
rod(RF_I, RF_T, 14, "#2E927F"); // 右前转向拉杆
rod(RF_T, RF_C, 21, "#687B87"); // 右前转向节臂
rod(LR_P, LR_H, 42, "#90729B"); // 左后纵向摆臂
rod(LR_H, LR_C, 37, "#687B87"); // 左后轮轴
rod(LR_D, LR_H, 18, "#90729B"); // 左后减振器下耳示意
rod(LR_D, LR_U, 32, "#D37543"); // 左后减振器
rod(RR_P, RR_H, 42, "#90729B"); // 右后纵向摆臂
rod(RR_H, RR_C, 37, "#687B87"); // 右后轮轴
rod(RR_D, RR_H, 18, "#90729B"); // 右后减振器下耳示意
rod(RR_D, RR_U, 32, "#D37543"); // 右后减振器
rod(LF_A, RF_A, 34, "#246D82"); // 前副车架前横向连接示意
rod(LF_P, RF_P, 38, "#246D82"); // 前副车架后横向连接示意
rod(LF_A, LF_P, 32, "#246D82"); // 左副车架内支架示意
rod(RF_A, RF_P, 32, "#246D82"); // 右副车架内支架示意
rod(LF_I, RF_I, 28, "#2E927F"); // 转向齿条壳体示意
rod(LR_P, RR_P, 68, "#90729B"); // 后桥枢轴横管示意
rod(LR_J, RR_J, 20, "#725483"); // 后桥前横置扭杆示意
rod(LR_V, RR_V, 20, "#725483"); // 后桥后横置扭杆示意
tyre(LF_C, LF_N, front_rim_diameter + 2 * front_tyre_width * front_aspect_ratio, front_rim_diameter, front_tyre_width); // 左前轮胎包络
tyre(RF_C, RF_N, front_rim_diameter + 2 * front_tyre_width * front_aspect_ratio, front_rim_diameter, front_tyre_width); // 右前轮胎包络
tyre(LR_C, LR_N, rear_rim_diameter + 2 * rear_tyre_width * rear_aspect_ratio, rear_rim_diameter, rear_tyre_width); // 左后轮胎包络
tyre(RR_C, RR_N, rear_rim_diameter + 2 * rear_tyre_width * rear_aspect_ratio, rear_rim_diameter, rear_tyre_width); // 右后轮胎包络
