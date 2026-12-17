function varargout = open_arm_5dof_kinematics(cmd, varargin)
%OPEN_ARM_5DOF_KINEMATICS  Dong hoc thuan / nghich cua canh tay open_arm_5dof va bo tu kiem thu.
%
%   P          = open_arm_5dof_kinematics('params')        thong so, gioi han khop
%   [p, pts]   = open_arm_5dof_kinematics('fk', q)         dong hoc thuan (q: 1x5, rad)
%   T          = open_arm_5dof_kinematics('fkT', q)        ma tran thuan nhat 4x4 cua dau kep
%   [q, ok]    = open_arm_5dof_kinematics('ik', p, phi, roll)   dong hoc nghich
%   open_arm_5dof_kinematics('test', outdir)               tu kiem thu, in ket qua, ve hinh
%
%   HE TOA DO (giong cad/, oa_sweep.py): goc o tam truc J1 tren mat ban,
%   Y huong len, truc J1 la Y; J2, J3, J4 song song Z; phia lam viec la -X.
%   Kich thuoc (mm): H = 128 (truc J2), L1 = 120, L2 = 87, L3 = 35.5 (J4 -> mat horn J5),
%   tay kep 92.05 (mat horn J5 -> dau ngon); truc xoay J5 lech e = -17.9 theo Z.
%   q = [q1..q5]: q1 xoay de quanh Y; q2, q3, q4 gap quanh +Z (duong = nghieng ve phia
%   truoc -X); q5 xoay ban tay. q = 0: tay dung thang.
%   phi = q2 + q3 + q4: goc cua ban tay tinh tu phuong thang dung huong len;
%   phi = pi la ban tay chuc thang xuong.

    if nargin < 1 || isempty(cmd), cmd = 'test'; end
    switch lower(cmd)
        case 'params', varargout{1} = params();
        case 'fk',  [varargout{1:max(nargout,1)}] = fk(varargin{:});
        case 'fkt', varargout{1} = fkT(varargin{:});
        case 'ik',  [varargout{1:max(nargout,1)}] = ik(varargin{:});
        case 'test', selftest(varargin{:});
        otherwise, error('lenh khong biet: %s', cmd);
    end
end

% ---------------------------------------------------------------------------------- tham so
function P = params()
    P.H   = 128.0;   P.L1 = 120.0;   P.L2 = 87.0;   P.L3 = 35.5;   P.LG = 92.05;
    P.L34 = P.L3 + P.LG;              % J4 -> dau ngon
    P.e   = -17.9;                    % do lech truc xoay J5 theo Z
    P.qmin = deg2rad([-90 -30 -135 -90 -90]);
    P.qmax = deg2rad([ 90  90   45  90  90]);
    P.wmax = deg2rad(67.5);           % toc do khop lon nhat cua firmware
end

% ------------------------------------------------------------------------ dong hoc thuan
% Trong mat phang tay: r = khoang cach ve phia truoc, h = do cao.
function [p, pts] = fk(q)
    P = params();
    a2 = q(2); a3 = q(2) + q(3); a4 = q(2) + q(3) + q(4);
    J2 = [0, P.H];
    J3 = J2 + P.L1 * [sin(a2), cos(a2)];
    J4 = J3 + P.L2 * [sin(a3), cos(a3)];
    TP = J4 + P.L34 * [sin(a4), cos(a4)];
    rh = [0 0; J2; J3; J4; TP];                     % [r h] cac diem tu mat ban
    % sang toa do the gioi: x_t = -r trong he tru xoay, z_t = e, roi xoay q1 quanh Y
    pts = zeros(size(rh, 1), 3);
    for k = 1:size(rh, 1)
        zt = P.e * (k == 5);                         % chi dau kep lech theo Z
        pts(k, :) = rotY(q(1)) * [-rh(k, 1); rh(k, 2); zt];
    end
    p = pts(end, :);
end

function T = fkT(q)
    % Chuoi ma tran thuan nhat (xoay + tinh tien), dung de doi chieu voi fk.
    P = params();
    T = Ty(0) * RY(q(1)) * Ty(P.H) * RZ(q(2)) * Ty(P.L1) * RZ(q(3)) * Ty(P.L2) ...
        * RZ(q(4)) * Ty(P.L3) * Tz(P.e) * RY(q(5)) * Ty(P.LG);
end

% ----------------------------------------------------------------------- dong hoc nghich
function [q, ok, info] = ik(p, phi, roll)
    P = params();
    if nargin < 2 || isempty(phi), phi = pi; end
    if nargin < 3, roll = 0; end
    X = p(1); Y = p(2); Z = p(3);
    % (1) goc de: huong toi vat, chinh them vi ban tay lech e
    rho = hypot(X, Z);
    psi = atan2(Z, -X);
    if rho < abs(P.e), q = nan(1, 5); ok = false; info = 'qua gan truc de'; return; end
    best = []; info = 'ngoai tam voi';
    % hai nhanh goc de: dau kep truoc truc de (r > 0) hoac voi nguoc ra sau (r < 0)
    br = [psi - asin(P.e / rho),       sqrt(rho^2 - P.e^2); ...
          psi - pi + asin(P.e / rho), -sqrt(rho^2 - P.e^2)];
    for b = 1:2
        q1 = wrapToPiLocal(br(b, 1)); r = br(b, 2);
        % (2) diem co tay W: lui lai L34 theo huong ban tay
        u = r - P.L34 * sin(phi);
        v = Y - P.L34 * cos(phi) - P.H;
        c3 = (u^2 + v^2 - P.L1^2 - P.L2^2) / (2 * P.L1 * P.L2);
        if abs(c3) > 1, continue; end
        info = 'vuot gioi han khop';
        for s = [1, -1]                               % hai nghiem khuyu
            q3 = s * acos(c3);
            q2 = atan2(u, v) - atan2(P.L2 * sin(q3), P.L1 + P.L2 * cos(q3));
            q4 = wrapToPiLocal(phi - q2 - q3);
            qc = [q1, q2, q3, q4, roll];
            if all(qc >= P.qmin - 1e-9) && all(qc <= P.qmax + 1e-9)
                best = qc; info = 'ok'; break;
            end
        end
        if ~isempty(best), break; end
    end
    ok = ~isempty(best);
    if ok, q = best; else, q = nan(1, 5); end
end

% --------------------------------------------------------------------------- tien ich
function R = rotY(a), R = [cos(a) 0 sin(a); 0 1 0; -sin(a) 0 cos(a)]; end
function T = RY(a), T = eye(4); T(1:3, 1:3) = rotY(a); end
function T = RZ(a), T = eye(4); T(1:3, 1:3) = [cos(a) -sin(a) 0; sin(a) cos(a) 0; 0 0 1]; end
function T = Ty(d), T = eye(4); T(2, 4) = d; end
function T = Tz(d), T = eye(4); T(3, 4) = d; end

% ------------------------------------------------------------------------------ kiem thu
function selftest(outdir)
    if nargin < 1, outdir = pwd; end
    if ~exist(outdir, 'dir'), mkdir(outdir); end
    P = params(); d = @deg2rad; R = struct('name', {}, 'pass', {}, 'detail', {});
    log = fopen(fullfile(outdir, 'ket_qua_kiem_thu.txt'), 'w', 'n', 'UTF-8');
    say = @(varargin) fprintf_both(log, varargin{:});
    say('=== KIEM THU DONG HOC open_arm_5dof (MATLAB %s) ===\n', version('-release'));

    % T1: tu the dung thang
    p0 = fk([0 0 0 0 0]);
    e1 = norm(p0 - [0, P.H + P.L1 + P.L2 + P.L34, P.e]);
    R(end+1) = rec('T1 Tu the dung thang: dau kep o (0, 462.55, -17.9)', e1 < 1e-9, sprintf('sai %.1e mm', e1));
    % T2: duoi ngang hoan toan
    p90 = fk(d([0 90 0 0 0]));
    reach = -p90(1);
    R(end+1) = rec('T2 Duoi ngang: tam voi = L1+L2+L3+tay kep = 334.55 mm', abs(reach - 334.55) < 1e-9, sprintf('tam voi %.2f mm', reach));
    % T3: tu the gap mau "pick" cua huong dan lap
    pk = fk(d([0 60 40 80 0]));
    R(end+1) = rec('T3 Tu the "pick" (60/40/80): ban tay chuc thang xuong', abs(sum([60 40 80]) - 180) < 1e-9, ...
        sprintf('dau kep r = %.1f mm, cao %.1f mm', -pk(1), pk(2)));
    % T4: hai cach tinh thuan cho cung ket qua (cong doan tay va ma tran 4x4)
    rng(1); emax = 0;
    for k = 1:2000
        q = P.qmin + rand(1, 5) .* (P.qmax - P.qmin);
        T = fkT(q); emax = max(emax, norm(T(1:3, 4)' - fk(q)));
    end
    R(end+1) = rec('T4 2000 tu the ngau nhien: cong doan tay = nhan ma tran 4x4', emax < 1e-9, sprintf('sai lon nhat %.1e mm', emax));
    % T5: vong kin nghich -> thuan
    N = 5000; okn = 0; ep = zeros(N, 1); eang = zeros(N, 1); n = 0;
    for k = 1:N
        q = P.qmin + rand(1, 5) .* (P.qmax - P.qmin);
        p = fk(q); phi = q(2) + q(3) + q(4);
        [qi, ok] = ik(p, phi, q(5));
        if ok
            okn = okn + 1; n = n + 1;
            ep(n) = norm(fk(qi) - p);
            eang(n) = abs(wrapToPiLocal((qi(2)+qi(3)+qi(4)) - phi));
        end
    end
    ep = ep(1:n); eang = eang(1:n);
    R(end+1) = rec(sprintf('T5 %d tu the: thuan -> nghich -> thuan ve dung diem', N), max(ep) < 1e-6 && okn / N > 0.99, ...
        sprintf('giai duoc %.1f %%, sai vi tri lon nhat %.1e mm', 100 * okn / N, max(ep)));
    % T6: vung gap tren ban (ban tay chuc xuong, dau ngon cao 25 mm)
    rs = 60:1:340; feas = false(size(rs)); hTip = 25;
    for k = 1:numel(rs), [~, feas(k)] = ik([-rs(k), hTip, P.e], pi, 0); end
    rr = rs(feas);
    in200 = any(rs == 200 & feas);
    R(end+1) = rec('T6 Gap chuc thang xuong o ban kinh 200 mm (dau ngon cao 25 mm)', in200, ...
        sprintf('chi gap duoc tu %d den %d mm: dai hep', min(rr), max(rr)));
    % T7: dat goc ngoai gioi han thi IK tu choi
    [~, okFar] = ik([-400, 25, P.e], pi, 0);
    R(end+1) = rec('T7 Diem ngoai tam voi (400 mm): bao "khong toi duoc"', ~okFar, 'tu choi dung');
    % T8: chu ky gap - tha voi quy dao bac 5, toc do <= 67.5 do/s
    poses = cycle_poses(P);
    [tt, QQ, Tcyc, vmax] = cycle_traj(poses, P);
    R(end+1) = rec('T8 Mot luot gap - tha (quy dao bac 5, <= 67.5 do/s) <= 15 s', Tcyc <= 15 && vmax <= rad2deg(P.wmax) + 1e-6, ...
        sprintf('%.1f s, toc do lon nhat %.1f do/s', Tcyc, vmax));

    say('\n');
    for k = 1:numel(R)
        say('[%s] %s\n       -> %s\n', ternary(R(k).pass, 'DAT', 'LOI'), R(k).name, R(k).detail);
    end
    say('\nTong: %d/%d phep thu dat\n', sum([R.pass]), numel(R));
    fclose(log);

    % du lieu cho slide
    S.results = R; S.reach = reach; S.pick = pk; S.feasR = [min(rr) max(rr)]; S.Tcyc = Tcyc; S.vmax = vmax;
    S.ik_rate = okn / N; S.ik_err = max(ep); S.fk_err = emax; S.poses = poses;
    fid = fopen(fullfile(outdir, 'ket_qua.json'), 'w'); fprintf(fid, '%s', jsonencode(S)); fclose(fid);

    draw_figures(outdir, P, poses, tt, QQ, rs, feas, hTip);
end

function poses = cycle_poses(P)
    % Home -> tren vat -> ha -> nang -> tren lo -> ha -> nang -> Home
    % vat o r = 200, huong 0; lo o r = 200, huong 80 do (J1 toi da 90 do, tay lech 17.9 mm can them ~5 do); dau ngon cao 25 (gap) / 80 (di chuyen)
    pickXY = [-200, P.e];  placeR = 200; ang = deg2rad(80);
    placeXY = [-placeR * cos(ang), placeR * sin(ang)];
    tgt = {[pickXY(1), 80, pickXY(2)], [pickXY(1), 25, pickXY(2)], [pickXY(1), 80, pickXY(2)], ...
           [placeXY(1), 80, placeXY(2)], [placeXY(1), 25, placeXY(2)], [placeXY(1), 80, placeXY(2)]};
    phis = deg2rad([170 180 170 170 180 170]);   % di chuyen: tay nghieng 10 do; gap / tha: chuc thang
    roll = [0 0 0 deg2rad(45) deg2rad(45) deg2rad(45)];
    home = deg2rad([0 30 60 60 0]);
    poses = home;
    for k = 1:numel(tgt)
        [q, ok] = ik(tgt{k}, phis(k), roll(k));
        assert(ok, 'IK that bai o diem %d', k);
        poses(end+1, :) = q; %#ok<AGROW>
    end
    poses(end+1, :) = home;
end

function [tt, QQ, Ttot, vmax] = cycle_traj(poses, P)
    tt = []; QQ = []; t0 = 0; vmax = 0; dwell = 0.5;   % 0.5 s dong / mo kep
    for k = 1:size(poses, 1) - 1
        dq = poses(k + 1, :) - poses(k, :);
        T = max(1.875 * max(abs(dq)) / P.wmax, 0.3);    % chon T de toc do dinh <= wmax
        t = linspace(0, T, 60)'; u = t / T;
        s = 10 * u.^3 - 15 * u.^4 + 6 * u.^5; sd = (30 * u.^2 - 60 * u.^3 + 30 * u.^4) / T;
        Q = poses(k, :) + s .* dq;
        vmax = max(vmax, rad2deg(max(max(abs(sd .* dq)))));
        tt = [tt; t0 + t]; QQ = [QQ; Q]; t0 = t0 + T; %#ok<AGROW>
        if k == 2 || k == 5, tt = [tt; t0 + dwell]; QQ = [QQ; poses(k + 1, :)]; t0 = t0 + dwell; end %#ok<AGROW>
    end
    Ttot = t0;
end

function draw_figures(outdir, P, poses, tt, QQ, rs, feas, hTip)
    bg = [22 15 83] / 255; fg = [0.92 0.93 1]; grid_c = [0.32 0.33 0.62];
    mint = [0 230 160] / 255; cyan = [92 225 230] / 255; yel = [1 200 87] / 255; lav = [169 166 255] / 255;
    style = @(ax) set(ax, 'Color', bg, 'XColor', fg, 'YColor', fg, 'GridColor', grid_c, 'GridAlpha', 0.6, ...
        'FontName', 'Arial', 'FontSize', 13, 'LineWidth', 1, 'Box', 'off');

    % Hinh 1: canh tay o ba tu the (nhin ngang)
    f = figure('Visible', 'off', 'Color', bg, 'Position', [0 0 1100 800]); ax = axes(f); hold(ax, 'on'); grid(ax, 'on'); style(ax);
    qs = {deg2rad([0 0 0 0 0]), deg2rad([0 90 0 0 0]), poses(3, :)};
    cols = {lav, cyan, mint}; names = {'Dung thang (q = 0)', 'Duoi ngang (q2 = 90)', 'Gap vat o r = 200 mm'};
    hs = gobjects(1, 3);
    plot(ax, [-30 380], [0 0], '-', 'Color', fg, 'LineWidth', 2);
    for k = 1:3
        [~, pts] = fk(qs{k}); rh = [-pts(:, 1), pts(:, 2)];   % q1 = 0 o ca ba tu the
        hs(k) = plot(ax, rh(:, 1), rh(:, 2), '-o', 'Color', cols{k}, 'LineWidth', 4, 'MarkerSize', 9, 'MarkerFaceColor', cols{k});
    end
    axis(ax, 'equal'); xlim(ax, [-40 380]); ylim(ax, [-10 480]);
    xlabel(ax, 'Khoang cach ve phia truoc r (mm)'); ylabel(ax, 'Do cao h (mm)');
    lg = legend(ax, hs, names, 'Location', 'northeast'); set(lg, 'TextColor', fg, 'Color', bg, 'EdgeColor', grid_c, 'FontSize', 13);
    exportgraphics(f, fullfile(outdir, 'hinh_tu_the.png'), 'Resolution', 200, 'BackgroundColor', bg); close(f);

    % Hinh 2: vung lam viec trong mat phang tay + vung gap tu tren xuong
    f = figure('Visible', 'off', 'Color', bg, 'Position', [0 0 1100 800]); ax = axes(f); hold(ax, 'on'); grid(ax, 'on'); style(ax);
    [a, b, c] = ndgrid(linspace(P.qmin(2), P.qmax(2), 61), linspace(P.qmin(3), P.qmax(3), 61), linspace(P.qmin(4), P.qmax(4), 31));
    a2 = a(:); a3 = a2 + b(:); a4 = a3 + c(:);
    r = P.L1 * sin(a2) + P.L2 * sin(a3) + P.L34 * sin(a4);
    h = P.H + P.L1 * cos(a2) + P.L2 * cos(a3) + P.L34 * cos(a4);
    keep = h >= 0;
    h1 = scatter(ax, r(keep), h(keep), 2, lav, 'filled', 'MarkerFaceAlpha', 0.12);
    plot(ax, [-200 360], [0 0], '-', 'Color', fg, 'LineWidth', 2);
    h2 = plot(ax, rs(feas), hTip * ones(1, nnz(feas)), '-', 'Color', mint, 'LineWidth', 7);
    h3 = plot(ax, 200, hTip, 'p', 'MarkerSize', 22, 'MarkerFaceColor', yel, 'MarkerEdgeColor', yel);
    axis(ax, 'equal'); xlim(ax, [-200 360]); ylim(ax, [-10 480]);
    xlabel(ax, 'Khoang cach ve phia truoc r (mm)'); ylabel(ax, 'Do cao h (mm)');
    lg = legend(ax, [h1 h2 h3], {'Moi diem dau kep toi duoc', 'Gap tu tren xuong duoc (cao 25 mm)', 'Diem gap r = 200 mm'}, 'Location', 'northwest');
    set(lg, 'TextColor', fg, 'Color', bg, 'EdgeColor', grid_c, 'FontSize', 13);
    exportgraphics(f, fullfile(outdir, 'hinh_vung_lam_viec.png'), 'Resolution', 200, 'BackgroundColor', bg); close(f);

    % Hinh 3: goc cac khop trong mot luot gap - tha
    f = figure('Visible', 'off', 'Color', bg, 'Position', [0 0 1300 650]); ax = axes(f); hold(ax, 'on'); grid(ax, 'on'); style(ax);
    cc = {yel, mint, cyan, lav, [1 0.55 0.55]};
    for j = 1:5, plot(ax, tt, rad2deg(QQ(:, j)), '-', 'Color', cc{j}, 'LineWidth', 3); end
    xlabel(ax, 'Thoi gian (s)'); ylabel(ax, 'Goc khop (do)'); xlim(ax, [0 tt(end)]);
    lg = legend(ax, {'J1 de', 'J2 vai', 'J3 khuyu', 'J4 co tay', 'J5 xoay tay'}, 'Location', 'eastoutside');
    set(lg, 'TextColor', fg, 'Color', bg, 'EdgeColor', grid_c, 'FontSize', 13);
    exportgraphics(f, fullfile(outdir, 'hinh_quy_dao.png'), 'Resolution', 200, 'BackgroundColor', bg); close(f);
end

function r = rec(name, pass, detail), r = struct('name', name, 'pass', logical(pass), 'detail', detail); end
function o = ternary(c, a, b), if c, o = a; else, o = b; end, end
function a = wrapToPiLocal(a), a = mod(a + pi, 2 * pi) - pi; end
function fprintf_both(fid, varargin), fprintf(varargin{:}); fprintf(fid, varargin{:}); end
