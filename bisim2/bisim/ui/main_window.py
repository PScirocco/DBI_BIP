"""UIシェル（T6）: MainWindow ＋ 5タブ ＋ ステータスバー ＋ メニュー ＋ 実行スレッド。

- 状態: 実行シーケンス Config（:class:`bisim.model.Sequence`）＋ アプリ Config
  （:class:`bisim.model.AppConfig`）＋ ログ（:class:`bisim.logio.Logger`）
- 実行は :class:`SimWorker`（QThread）から :func:`bisim.engine.run_sequence` を回す
- 中断・再開＝メモリ保持のみ。停止＝保存要否ダイアログ → 日時付きで出力（仕様 7）
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QThread, QTimer, Signal
from PySide6.QtGui import QActionGroup
from PySide6.QtWidgets import (
    QApplication, QFileDialog, QMainWindow, QMessageBox, QTabWidget,
)

from bisim import __version__, engine, naming
from bisim.logio import Logger
from bisim.model import RECIPE_EXT, SEQ_EXT, AppConfig, Recipe, Sequence, StopState
from bisim.paths import APP_CONFIG_PATH
from bisim.ui import i18n
from bisim.ui.i18n import off_change, on_change, set_lang, t
from bisim.ui.tabs import FoldersTab, ResultsTab, RunTab, StepConfigTab, StepsTab
from bisim.ui.tabs._common import set_recipe_status

_TAB_KEYS = ["tab.folders", "tab.steps", "tab.config", "tab.run", "tab.results"]


# --------------------------------------------------------------------------- #
@dataclass(eq=False)
class ResultEntry:
    """⑤結果タブが表示に使う 1 ステップぶんの出力。"""

    nn: int
    recipe_name: str
    is_movie: bool
    outputs: dict = field(default_factory=dict)   # kind -> Path
    stopped_at: str | None = None
    seconds_per_frame: float = 0.0     # 1フレームあたりの加速込み Aging 時間（静止画は 0）
    base_aging_seconds: float = 0.0    # このレシピ開始時点での累積 Aging 時間
    input_black: dict | None = None    # 最後に処理した入力フレームの黒の画素（⑤の deg2 表示で除く。5-4）


# --------------------------------------------------------------------------- #
class SimWorker(QThread):
    sig_started = Signal(int)
    sig_step = Signal(int, int, str)                    # pos, n, name
    sig_progress = Signal(int, int, int, int, object)   # pos, n, frame, total, QImage|None
    sig_aging = Signal(str)
    sig_step_done = Signal(int, object)                 # nn, ResultEntry
    sig_finished = Signal(bool)                         # stopped
    sig_error = Signal(str)

    def __init__(self, sequence: Sequence, model, control, logger,
                 only_index=None, max_frames=None, resume=None):
        super().__init__()
        self.sequence = sequence
        self.model = model
        self.control = control
        self.logger = logger
        self.only_index = only_index
        self.max_frames = max_frames
        self.resume = resume
        self.stopped_result: engine.RunResult | None = None
        self._cum_done = 0.0
        self._cum_by_idx: dict = {}                     # ステップ（0始まり）→ 実行後の累積 Aging 時間
        self._cur_idx: int | None = None
        self._dt_accel = 0.0
        self._indices = ([only_index] if only_index is not None
                         else list(range(len(sequence.recipes))))

    # -- callbacks from engine --
    def _progress(self, pos, n, fd, ft, preview_bgr):
        if fd == 1:
            idx = self._indices[pos]
            r = self.sequence.recipes[idx]
            self.sig_step.emit(pos, n, r.recipe_name)
            self._dt_accel = self._seconds_per_frame(r)
            self._cur_idx = idx
            # 継承するステップは継承元の累積から、しなければ 0 から（engine.run_sequence と同じ）
            src = self.sequence.inherit_source(idx)
            self._cum_done = self._cum_by_idx.get(src, 0.0) if src is not None else 0.0
        if fd == ft or fd % 10 == 0 or fd == 1:
            from bisim.ui.widgets import bgr_to_qimage
            qimg = bgr_to_qimage(preview_bgr) if preview_bgr is not None else None
            self.sig_progress.emit(pos, n, fd, ft, qimg)
            live = self._cum_done + fd * self._dt_accel
            self.sig_aging.emit(engine.format_aging(live))

    def _seconds_per_frame(self, r: Recipe) -> float:
        """ライブ表示用の1フレームあたりの加速込み Aging 時間（run_recipe と同じ規則）。"""
        if r.is_eval:
            return 0.0                               # 評価ステップは Aging しない
        accel = float(r.sim_param["ACCEL_RATIO"])
        if Path(r.input_image).suffix.lower() == ".mp4":
            fps, _ = engine.movie_meta(Path(self.sequence.folders["input_image"]) / r.input_image)
            return accel / fps if fps > 0 else 0.0
        return accel / engine.STILL_AGING_FPS

    def _step_done(self, res: engine.RunResult):
        if res.stopped:
            self.stopped_result = res
            return
        self._cum_done = res.cumulative_aging_seconds
        if self._cur_idx is not None:
            self._cum_by_idx[self._cur_idx] = res.cumulative_aging_seconds
        self.sig_aging.emit(engine.format_aging(res.cumulative_aging_seconds))
        outputs = engine.write_recipe_outputs(
            result=res, folders=self.sequence.folders,
            sequence_name=self.sequence.sequence_name, model=self.model,
            model_param=self.sequence.panel.model_param,
            log=self.logger)
        entry = ResultEntry(nn=int(res.nn), recipe_name=res.recipe_name,
                            is_movie=res.is_movie, outputs=outputs,
                            seconds_per_frame=res.dt_accel,
                            base_aging_seconds=res.cumulative_aging_seconds - res.aging_seconds,
                            input_black=res.input_black)
        self.sig_step_done.emit(entry.nn, entry)

    def run(self):
        self.sig_started.emit(len(self._indices))
        try:
            results = engine.run_sequence(
                sequence=self.sequence, model=self.model,
                only_index=self.only_index, control=self.control,
                progress_cb=self._progress, step_done_cb=self._step_done,
                log=self.logger, max_frames=self.max_frames, resume=self.resume)
        except Exception as e:  # noqa: BLE001  (UI にまとめて表示)
            self.sig_error.emit(f"{type(e).__name__}: {e}")
            return
        self.sig_finished.emit(any(r.stopped for r in results))


# --------------------------------------------------------------------------- #
class MainWindow(QMainWindow):
    sig_log = Signal(str)

    def __init__(self):
        super().__init__()
        self._apply_default_geometry()

        self.app_config = AppConfig.load_or_default(APP_CONFIG_PATH)
        i18n.LANG = self.app_config.language
        self.logger = Logger(max_mb=self.app_config.log_max_mb)

        self.sequence = Sequence()
        for k, v in self.app_config.default_folders.items():
            if k in self.sequence.folders and v and Path(v).is_dir():
                self.sequence.folders[k] = v      # 直近使用フォルダ（存在するものだけ）を初期値に
        # 直近のフォルダにパネル設定の標準ファイルが無ければ（古い bisim_app.json など）標準のフォルダへ
        panel_msgs = self.sequence.use_standard_panel_folders_if_missing()
        self._seq_path: Path | None = None
        self.results: dict[int, ResultEntry] = {}
        self.current_row: int | None = None
        # nn(int) -> 停止状態。永続形は self.sequence.stops（NN文字列キー）。両者を同期して持つ
        self._stopped_states: dict[int, StopState] = {}
        self._resume_nn: int | None = None   # 「停止位置から再開」実行中のステップ NN

        self.model = None
        self.control = engine.RunControl()
        self.worker: SimWorker | None = None
        self._max_frames = None
        self._t0 = 0.0
        self._paused_total = 0.0
        self._pause_t0: float | None = None

        self.tabs = QTabWidget()
        self.folders_tab = FoldersTab(self)
        self.steps_tab = StepsTab(self)
        self.config_tab = StepConfigTab(self)
        self.run_tab = RunTab(self)
        self.results_tab = ResultsTab(self)
        for w in (self.folders_tab, self.steps_tab, self.config_tab,
                  self.run_tab, self.results_tab):
            self.tabs.addTab(w, "")
        self.setCentralWidget(self.tabs)
        # ③へ切り替えたら「前ステップの画像」を描き直す（④で前ステップを実行した後でも表示されるように）
        self.tabs.currentChanged.connect(
            lambda _i: self.config_tab.refresh_prev_preview()
            if self.tabs.currentWidget() is self.config_tab else None)

        self._build_menus()
        self._elapsed = QTimer(self)
        self._elapsed.setInterval(200)
        self._elapsed.timeout.connect(
            lambda: self.run_tab.on_calc_time(self._calc_elapsed()))

        self.sig_log.connect(self.run_tab.append_log)
        self.logger.add_listener(self.sig_log.emit)

        self.retranslate_all()
        on_change(self.retranslate_all)
        self.steps_changed()
        self.statusBar().showMessage(t("status.ready"))
        self.logger.action(f"BI-sim {__version__} 起動")
        for msg in panel_msgs:
            self.logger.action(f"パネル設定: {msg}")

    def _apply_default_geometry(self):
        """既定ウィンドウサイズ。縦は利用可能画面の約 80%（フルスクリーンにしない）。

        マウスでのリサイズ挙動（フォントは固定、画像エリアが伸縮）は変えない。
        """
        w, h = 1200, 760
        scr = QApplication.primaryScreen()
        if scr is not None:
            av = scr.availableGeometry()
            w = max(900, min(1200, int(av.width() * 0.92)))
            h = max(560, min(900, int(av.height() * 0.80)))
        self.resize(w, h)

    # ---- menus ----
    def _build_menus(self):
        self.menu_file = self.menuBar().addMenu("")
        self.act_open = self.menu_file.addAction("")
        self.act_open.triggered.connect(self.open_sequence)
        self.act_save = self.menu_file.addAction("")
        self.act_save.triggered.connect(self.save_sequence)
        self.act_save_as = self.menu_file.addAction("")
        self.act_save_as.triggered.connect(lambda: self.save_sequence(as_new=True))
        self.menu_file.addSeparator()
        self.act_recipe_load = self.menu_file.addAction("")
        self.act_recipe_load.triggered.connect(self.load_recipe)
        self.act_recipe_save = self.menu_file.addAction("")
        self.act_recipe_save.triggered.connect(self.save_recipe)

        self.menu_lang = self.menuBar().addMenu("")
        grp = QActionGroup(self)
        grp.setExclusive(True)
        self.act_lang_ja = self.menu_lang.addAction("")
        self.act_lang_en = self.menu_lang.addAction("")
        for a, code in ((self.act_lang_ja, "ja"), (self.act_lang_en, "en")):
            a.setCheckable(True)
            grp.addAction(a)
            a.triggered.connect(lambda _=False, c=code: self._set_lang(c))
        self.act_lang_ja.setChecked(i18n.LANG == "ja")
        self.act_lang_en.setChecked(i18n.LANG == "en")

    def _set_lang(self, code: str):
        set_lang(code)
        if self.app_config.language != i18n.LANG:
            self.app_config.language = i18n.LANG
            try:
                self.app_config.save(APP_CONFIG_PATH)
            except OSError:
                pass

    def retranslate_all(self):
        self.setWindowTitle(t("app.title"))
        for i, key in enumerate(_TAB_KEYS):
            self.tabs.setTabText(i, t(key))
        self.menu_file.setTitle(t("menu.file"))
        self.act_open.setText(t("menu.seq.open"))
        self.act_save.setText(t("menu.seq.save"))
        self.act_save_as.setText(t("menu.seq.save_as"))
        self.act_recipe_load.setText(t("menu.recipe.load"))
        self.act_recipe_save.setText(t("menu.recipe.save"))
        self.menu_lang.setTitle(t("menu.lang"))
        self.act_lang_ja.setText(t("menu.lang.ja"))
        self.act_lang_en.setText(t("menu.lang.en"))
        self.act_lang_ja.setChecked(i18n.LANG == "ja")
        self.act_lang_en.setChecked(i18n.LANG == "en")
        for w in (self.folders_tab, self.steps_tab, self.config_tab,
                  self.run_tab, self.results_tab):
            w.retranslate()

    # ---- sequence / recipe I/O ----
    def open_sequence(self):
        path, _ = QFileDialog.getOpenFileName(
            self, t("menu.seq.open"), "", t("dlg.seq_filter"))
        if not path:
            return
        try:
            seq = Sequence.load(path)
        except (OSError, ValueError) as e:
            QMessageBox.critical(self, t("dlg.err.title"), t("dlg.load_fail", msg=str(e)))
            return
        self.sequence = seq
        self._seq_path = Path(path)
        self.results.clear()
        # 停止状態はシーケンス JSON に内包（仕様 7）。開いた時点で ④「停止位置から再開」を有効化
        self._stopped_states = {int(nn): st for nn, st in seq.stops.items()
                                if nn.isdigit()}
        self.results_tab.clear_results()
        for name in engine.cleanup_empty_stop_dirs(seq.folders):
            self.logger.action(f"空の停止フォルダを削除: {name}")
        self.current_row = 0 if seq.recipes else None
        for msg in seq.load_warnings:
            self.logger.error(f"シーケンス読込の注意: {msg}")
        self.folders_changed()
        self.steps_changed()
        if self._stopped_states:
            self.logger.action(
                f"停止状態を読込: ステップ {', '.join(f'{n:02d}' for n in sorted(self._stopped_states))}")
        self.logger.action(f"シーケンス読込: {Path(path).name}（レシピ {len(seq.recipes)}）")
        self.statusBar().showMessage(t("status.seq_opened", name=seq.sequence_name), 4000)

    def save_sequence(self, as_new: bool = False):
        """シーケンス JSON 保存。ファイル名は常にシーケンス名（サニタイズ後）に一致させる。

        - 名前を付けて保存: 選んだファイル名からシーケンス名を取り直す。元のファイルは残す
        - 保存: シーケンス名が変わっていれば旧ファイルをリネーム（移動）する
        """
        old_path = self._seq_path
        if as_new or old_path is None:
            start = f"{naming.sanitize_name(self.sequence.sequence_name)}{SEQ_EXT}"
            chosen, _ = QFileDialog.getSaveFileName(
                self, t("menu.seq.save_as"), start, t("dlg.seq_filter"))
            if not chosen:
                return
            stem = Path(chosen).name
            for ext in (SEQ_EXT, ".json"):
                if stem.endswith(ext):
                    stem = stem[: -len(ext)]
                    break
            self.sequence.sequence_name = naming.sanitize_name(stem)
            path = Path(chosen).parent / f"{self.sequence.sequence_name}{SEQ_EXT}"
        else:
            self.sequence.sequence_name = naming.sanitize_name(self.sequence.sequence_name)
            path = old_path.parent / f"{self.sequence.sequence_name}{SEQ_EXT}"
        try:
            self.sequence.save(path)
        except OSError as e:
            QMessageBox.critical(self, t("dlg.err.title"), str(e))
            return
        # 「保存」でシーケンス名を変えたときだけ旧ファイルを消す（＝リネーム）。
        # 「名前を付けて保存」は別ファイルとして保存し、元のファイルは残す（評価メモ 261021B-1）
        if not as_new and old_path is not None and old_path.exists() and old_path != path:
            try:
                old_path.unlink()                      # 旧ファイルをリネーム（＝新規保存＋旧削除）
                self.logger.action(f"シーケンス改名: {old_path.name} → {path.name}")
            except OSError:
                pass
        self._seq_path = path
        self.steps_tab.refresh()                       # 名前欄をサニタイズ後の表記に更新
        self.run_tab.refresh_steps()
        self.logger.io("out", path.name)
        self.logger.action(f"シーケンス保存: {Path(path).name}")
        self.statusBar().showMessage(t("status.seq_saved", path=str(path)), 4000)

    def load_recipe(self):
        path, _ = QFileDialog.getOpenFileName(
            self, t("menu.recipe.load"), self.sequence.folders.get("model", ""),
            t("dlg.recipe_filter"))
        if not path:
            return
        try:
            recipe = Recipe.load(path)
        except (OSError, ValueError) as e:
            QMessageBox.critical(self, t("dlg.err.title"), t("dlg.load_fail", msg=str(e)))
            return
        self.sequence.recipes.append(recipe)
        self.current_row = len(self.sequence.recipes) - 1
        self.steps_changed()
        self.steps_tab._select_row(self.current_row)
        self.logger.action(f"レシピ読込: {Path(path).name}")
        if getattr(recipe, "_legacy_eval_temp", False):        # 以前の形式の PQ評価（2026-12-04）
            self.logger.action(f"以前の形式の PQ評価のレシピのため、固定温度 {recipe.fixed_temp_c:g}℃ にしました")
        self.statusBar().showMessage(t("status.recipe_loaded", name=recipe.recipe_name), 4000)

    def save_recipe(self):
        r = self._current_recipe()
        if r is None:
            QMessageBox.information(self, t("menu.recipe.save"), t("dlg.no_recipe"))
            return
        start = f"{r.recipe_name}{RECIPE_EXT}"
        path, _ = QFileDialog.getSaveFileName(
            self, t("menu.recipe.save"), start, t("dlg.recipe_filter"))
        if not path:
            return
        try:
            r.save(path)
        except OSError as e:
            QMessageBox.critical(self, t("dlg.err.title"), str(e))
            return
        self.logger.io("out", Path(path).name)
        self.statusBar().showMessage(t("status.recipe_saved", path=path), 4000)

    # ---- cross-tab coordination ----
    def _current_recipe(self) -> Recipe | None:
        rs = self.sequence.recipes
        if self.current_row is not None and 0 <= self.current_row < len(rs):
            return rs[self.current_row]
        return None

    def current_result(self) -> ResultEntry | None:
        return self.results.get(self.results_tab.current_idx())

    def folders_changed(self):
        self.folders_tab.refresh()
        self.persist_folders()

    def persist_folders(self):
        """現在のフォルダ設定を bisim_app.json に控える（次回起動の新規シーケンス初期値）。"""
        cur = {k: str(v) for k, v in self.sequence.folders.items()}
        if cur != self.app_config.default_folders:
            self.app_config.default_folders = cur
            try:
                self.app_config.save(APP_CONFIG_PATH)
            except OSError:
                pass

    def steps_changed(self):
        rs = self.sequence.recipes
        if self.current_row is not None and self.current_row >= len(rs):
            self.current_row = None if not rs else len(rs) - 1
        self.steps_tab.refresh()
        self.run_tab.refresh_steps()
        self.config_tab.load(self._current_recipe(), self.current_row)

    def select_step(self, row):
        self.current_row = row
        self.config_tab.load(self._current_recipe(), row)

    def goto_config(self):
        if self.current_row is None and self.sequence.recipes:
            self.steps_tab._select_row(0)
        self.tabs.setCurrentWidget(self.config_tab)

    def log_param_apply(self, recipe: Recipe):
        self.logger.action(f"レシピ '{recipe.recipe_name}' の設定を適用")

    # ---- run ----
    def _ensure_model(self, indices=None) -> bool:
        """シーケンスのパネル設定でモデルを用意する（パネル設定が変わっていたら作り直す）。

        ``indices`` のステップに BC設定の差し替えがあれば、そのファイルも実行前に検査する。
        前ステップ継承のステップで BC設定（個体）が前のステップと違えば実行させない（2026-11-25）。
        """
        seq = self.sequence
        bc_path, sm_path = seq.bcset_path(), seq.sm_path()
        key = engine.panel_key(bc_path, sm_path)       # 別のファイル・保存し直したファイルなら作り直す
        if self.model is None or getattr(self.model, "panel_key", None) != key:
            try:
                self.model = engine.CoreModel(bcset_path=bc_path, sm_path=sm_path, log=self.logger)
            except Exception as e:  # noqa: BLE001
                self.model = None
                self.logger.error(f"パネル設定を使えません: {e}")
                QMessageBox.critical(self, t("dlg.err.title"), t("panel.err.run", msg=str(e)))
                return False
            self.logger.action(f"パネル設定を読込: BC設定 {bc_path.name} / サブモデル {sm_path.name}")
        for i in indices or []:
            if seq.recipes[i].bcset_override:
                chk = engine.check_bcset(seq.bcset_path(i))
                problems = list(chk.problems)
                sm_bands = self.model.sm_dict["DEG_2D_BC_IxDEG_R"].shape[0]
                if chk.ok and chk.data["BC_BAND_NUM"] != sm_bands:
                    problems.append(f"Band 数 {chk.data['BC_BAND_NUM']} がサブモデルの Band 数 {sm_bands} と違います")
                if problems:
                    msg = t("panel.err.step_bc", n=i + 1, name=Path(seq.recipes[i].bcset_override).name,
                            problems="\n".join(problems))
                    self.logger.error(msg)
                    QMessageBox.critical(self, t("dlg.err.title"), msg)
                    return False
        refs = seq.step_ref_problems(indices)
        if refs:                                       # ステップ指定の継承元が未指定・後ろ（2026-12-04）
            msg = t("panel.err.stepref", items="\n".join(t(f"panel.err.stepref_{why}", n=n) for n, why in refs))
            self.logger.error(msg)
            QMessageBox.critical(self, t("dlg.err.title"), msg)
            return False
        chain = seq.bcset_chain_problems(indices)
        if chain:
            msg = t("panel.err.chain", items="\n".join(t("panel.err.chain_item", n=n, a=a, b=b) for n, a, b in chain))
            self.logger.error(msg)
            QMessageBox.critical(self, t("dlg.err.title"), msg)
            return False
        return True

    def _calc_elapsed(self) -> float:
        """一時停止中の時間を除いた実PC計算時間。"""
        now = time.time()
        paused = self._paused_total + (now - self._pause_t0 if self._pause_t0 else 0.0)
        return now - self._t0 - paused

    def resumable_nn_for_selected(self) -> int | None:
        """④の選択ステップに再開できる停止状態があれば NN を返す。"""
        i = self.run_tab.selected_index()
        if i is None:
            return None
        st = self._stopped_states.get(i + 1)
        if st is None:
            return None
        # 動画（Aging・評価とも）と静止画 Aging は途中から再開できる。静止画の評価は1フレームなので対象外
        return i + 1 if (st.is_movie or not self.sequence.recipes[i].is_eval) else None

    # ---- 停止状態（_stopped_states ⇔ sequence.stops）の同期・永続化 ----
    def _set_stop(self, nn: int, st: StopState) -> None:
        self._stopped_states[nn] = st
        self.sequence.stops[f"{nn:02d}"] = st

    def _clear_stop(self, nn: int) -> None:
        self._stopped_states.pop(nn, None)
        self.sequence.stops.pop(f"{nn:02d}", None)

    def _autosave_sequence(self) -> None:
        """停止状態を書いた後、シーケンス JSON に反映する（仕様 7）。

        保存先が未定なら「名前を付けて保存」を促す（方針 doc の想定どおり）。
        """
        if self._seq_path is not None:
            try:
                self.sequence.save(self._seq_path)
                self.logger.io("out", self._seq_path.name)
                self.logger.action(f"シーケンス自動保存（停止状態を反映）: {self._seq_path.name}")
            except OSError as e:
                QMessageBox.warning(self, t("dlg.err.title"), str(e))
        else:
            QMessageBox.information(self, t("run.save.title"), t("dlg.stop_needs_save"))
            self.save_sequence(as_new=True)

    def run_steps(self, mode: str):
        if self.worker is not None:
            return
        rs = self.sequence.recipes
        if not rs:
            QMessageBox.information(self, t("run.msg.title"), t("run.msg.nosteps"))
            return
        resume_plan = None
        self._resume_nn = None
        if mode == "resume":
            only = self.run_tab.selected_index()
            st = self._stopped_states.get(only + 1) if only is not None else None
            if st is None:
                QMessageBox.information(self, t("run.resume.title"), t("run.msg.no_resume"))
                return
            resume_plan, err = engine.build_resume_plan(self.sequence.folders, st)
            if err:
                QMessageBox.warning(self, t("run.resume.title"), err)
                return
            self._resume_nn = only + 1
            ans = QMessageBox.question(
                self, t("run.resume.title"),
                t("run.resume.msg", name=st.recipe_name, f=st.frames_done,
                  ft=st.frames_total, aging=engine.format_aging(st.aging_seconds)))
            if ans != QMessageBox.StandardButton.Yes:
                return
            check = [only]
        elif mode == "selected":
            only = self.run_tab.selected_index()
            if only is None:
                QMessageBox.information(self, t("run.msg.title"), t("run.msg.nosteps"))
                return
            check = [only]
        else:
            only = None
            check = list(range(len(rs)))
        for i in check:
            needs_heatmap = rs[i].heatmap_mode != "fixed"        # PQ評価も（2026-12-04）
            if not rs[i].input_image or (needs_heatmap and not rs[i].heatmap):
                QMessageBox.warning(self, t("run.msg.title"), t("run.msg.unset", n=i + 1))
                return
        if not self._ensure_model(check):
            return

        for i in check:
            set_recipe_status(rs[i], "pending")
        self.control.reset()
        self.tabs.setCurrentWidget(self.run_tab)
        self.run_tab.set_running(True)
        self._set_editing_locked(True)
        self._t0 = time.time()
        self._paused_total = 0.0
        self._pause_t0 = None
        self._elapsed.start()
        if mode == "resume":
            self.logger.action(t("run.log.resume", name=rs[check[0]].recipe_name,
                                 f=resume_plan.frames_done))

        self.worker = SimWorker(self.sequence, self.model, self.control, self.logger,
                                only_index=only, max_frames=self._max_frames,
                                resume=resume_plan)
        self.worker.sig_started.connect(self.run_tab.on_run_started)
        self.worker.sig_step.connect(self._on_step)
        self.worker.sig_progress.connect(self.run_tab.on_progress)
        self.worker.sig_aging.connect(self.run_tab.on_aging_time)
        self.worker.sig_step_done.connect(self._on_step_done)
        self.worker.sig_finished.connect(self._on_finished)
        self.worker.sig_error.connect(self._on_error)
        self.worker.start()

    def _set_editing_locked(self, locked: bool) -> None:
        """実行中（一時停止中を含む）は ①②③タブとファイル操作（開く・保存・レシピ読込/保存）を使えなくする。

        実行中にパラメータの適用・ステップの削除や並べ替え・フォルダ変更・別シーケンスの読込をすると、
        計算の途中で条件が変わったり、結果が別のステップに付いたりするため（2026-10-22）。
        ④実行・⑤結果・言語切替は使える。
        """
        for w in (self.folders_tab, self.steps_tab, self.config_tab):
            self.tabs.setTabEnabled(self.tabs.indexOf(w), not locked)
        for a in (self.act_open, self.act_save, self.act_save_as,
                  self.act_recipe_load, self.act_recipe_save):
            a.setEnabled(not locked)

    # ---- 停止中のステップがあるときのステップ並べ替え（C）----
    def confirm_steps_shift(self) -> bool:
        """②で削除・複製・並べ替えをする前に呼ぶ。続けてよければ True。

        停止状態は「何番目のステップか（NN）」で覚えているため、ステップの位置が変わると
        別のステップに付いてしまい、別のレシピを別の停止データから再開しかねない。
        停止中のステップがあれば確認し、続けるなら停止状態（と _stops/ の実体）を破棄する。
        """
        if not self._stopped_states:
            return True
        names = "\n".join(f"  #{nn}  {st.recipe_name}" for nn, st in sorted(self._stopped_states.items()))
        ans = QMessageBox.question(self, t("steps.stops_reset.title"),
                                   t("steps.stops_reset.msg", steps=names))
        if ans != QMessageBox.StandardButton.Yes:
            return False
        for nn, st in sorted(self._stopped_states.items()):
            engine.remove_stop_checkpoint(self.sequence.folders, st)
            self.logger.action(f"ステップの並べ替えのため停止状態を破棄: {nn:02d} {st.recipe_name}")
        self._stopped_states.clear()
        self.sequence.stops.clear()
        if self._seq_path is not None:
            try:
                self.sequence.save(self._seq_path)
                self.logger.action(f"シーケンス自動保存（停止状態を破棄）: {self._seq_path.name}")
            except OSError as e:
                QMessageBox.warning(self, t("dlg.err.title"), str(e))
        self.run_tab.update_resume_btn()
        return True

    def pause_run(self):
        self.control.request_pause()
        if self._pause_t0 is None:
            self._pause_t0 = time.time()
        self.logger.action("中断（メモリ保持・出力なし）")

    def resume_run(self):
        self.control.request_resume()
        if self._pause_t0 is not None:
            self._paused_total += time.time() - self._pause_t0
            self._pause_t0 = None
        self.logger.action("再開")

    def stop_run(self):
        self.control.request_stop()
        self.logger.action("停止要求（現フレーム終了後に停止）")

    def _on_step(self, pos, n, name):
        self.run_tab.on_step(pos, n, name)
        idx = self._step_index(pos)
        if idx is not None:
            set_recipe_status(self.sequence.recipes[idx], "running")
            self.steps_tab.refresh()

    def _step_index(self, pos: int) -> int | None:
        if self.worker is None:
            return None
        idxs = self.worker._indices
        return idxs[pos] if 0 <= pos < len(idxs) else None

    def _on_step_done(self, nn: int, entry: ResultEntry):
        self.results[nn] = entry
        if 0 <= nn - 1 < len(self.sequence.recipes):
            set_recipe_status(self.sequence.recipes[nn - 1], "done")
        self.steps_tab.refresh()
        self.results_tab.add_result(nn)

    def _cleanup_worker(self):
        self._elapsed.stop()
        if self.worker is not None:
            self.worker.wait()

    def _on_finished(self, stopped: bool):
        self._cleanup_worker()
        saved = None
        if stopped and self.worker is not None and self.worker.stopped_result is not None:
            saved = self._handle_stopped(self.worker.stopped_result)
        elif not stopped and self._resume_nn is not None:
            self._finish_resume(self._resume_nn)
        self._resume_nn = None
        self.worker = None
        self._set_editing_locked(False)
        self.run_tab.on_finished(stopped)
        self.run_tab.update_resume_btn()
        if stopped:
            self.statusBar().showMessage(
                t("status.stopped") if saved else t("status.stopped_discard"), 5000)
        else:
            left, self._stop_dir_left = getattr(self, "_stop_dir_left", None), None
            if left:
                self.statusBar().showMessage(t("status.stop_dir_left", dir=left), 10000)
            else:
                self.statusBar().showMessage(t("status.run_done"), 4000)

    def _handle_stopped(self, res: engine.RunResult) -> bool:
        """停止結果を保存要否ダイアログにかける。保存したら True。"""
        nn = int(res.nn)
        recipe = self.sequence.recipes[nn - 1] if 0 <= nn - 1 < len(self.sequence.recipes) else None
        if recipe is not None:
            set_recipe_status(recipe, "stopped")
            self.steps_tab.refresh()
        ans = QMessageBox.question(
            self, t("run.save.title"),
            t("run.save.msg", name=res.recipe_name, f=res.frames_absolute))
        if ans != QMessageBox.StandardButton.Yes:
            engine.discard_recipe_outputs(res)
            self.logger.action(f"{self.sequence.sequence_name}_{res.nn}_{res.recipe_name} 停止（破棄）")
            return False
        ts = naming.timestamp(datetime.now())
        st, outputs = engine.write_stop_checkpoint(
            result=res, folders=self.sequence.folders,
            sequence_name=self.sequence.sequence_name, model=self.model,
            model_param=self.sequence.panel.model_param,
            timestamp=ts, log=self.logger)
        self._set_stop(nn, st)
        self._autosave_sequence()
        self.results[nn] = ResultEntry(nn=nn, recipe_name=res.recipe_name,
                                       is_movie=res.is_movie, outputs=outputs,
                                       stopped_at=ts,
                                       seconds_per_frame=res.dt_accel,
                                       base_aging_seconds=(res.cumulative_aging_seconds
                                                           - res.aging_seconds),
                                       input_black=res.input_black)
        self.results_tab.add_result(nn)
        self.run_tab.update_resume_btn()
        return True

    def _finish_resume(self, nn: int):
        """「停止位置から再開」が通常完了した → 停止状態を消してシーケンス JSON を更新。"""
        st = self._stopped_states.get(nn)
        if st is None:
            return
        removed = engine.remove_stop_checkpoint(self.sequence.folders, st)
        self._clear_stop(nn)
        self._autosave_sequence()
        self.logger.action(f"ステップ {nn:02d} を停止位置から再開し完了（停止状態を消去）")
        if not removed:
            # エクスプローラー等でフォルダを開いていると、中身は消えてもフォルダが残る（Windows）。
            # 実害はない（停止状態はシーケンス側から消してある）。空フォルダは次に開いたとき等に掃除する
            self.logger.error(t("run.log.stop_dir_left", dir=st.dir))
            self._stop_dir_left = st.dir
        self.run_tab.update_resume_btn()

    def _on_error(self, msg):
        self._cleanup_worker()
        self.worker = None
        self._set_editing_locked(False)
        self.run_tab.on_error(msg)
        self.logger.error(msg)
        QMessageBox.critical(self, t("dlg.err.title"), msg)

    # ---- lifecycle ----
    def closeEvent(self, e):  # noqa: N802
        if self.worker is not None:
            self.control.request_stop()
            self.control.request_resume()
            self.worker.wait(5000)
        self.results_tab._release_cap()
        off_change(self.retranslate_all)
        try:
            self.logger.remove_listener(self.sig_log.emit)
        except Exception:  # noqa: BLE001
            pass
        try:
            self.app_config.save(APP_CONFIG_PATH)
        except OSError:
            pass
        super().closeEvent(e)


# --------------------------------------------------------------------------- #
def run(argv=None) -> int:
    import sys

    from bisim.ui.theme import apply_light_theme, setup_matplotlib

    setup_matplotlib()
    app = QApplication.instance() or QApplication(argv if argv is not None else sys.argv)
    apply_light_theme(app)
    win = MainWindow()
    win.show()
    return app.exec()
