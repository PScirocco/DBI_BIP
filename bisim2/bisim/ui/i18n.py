"""簡易 i18n（本番GUI）

``prototype/i18n.py`` を土台に、レビュー反映の文言変更を入れたもの。
- 「劣化率」→「輝度残存率(1-劣化率) / lum. residual (1-degradation)」（出力トークン ``deg`` は不変。
  IP設計者レビュー3 で「1/劣化率 / inverse degradation」から再変更）
- 「累積ストレス」→「累積時間 / accumulated time」（出力トークン ``stat`` は不変）

Qt 非依存。``set_lang`` で切替、``t(key, **fmt)`` で引く。既定はリリース仕様どおり英語。
"""
from __future__ import annotations

LANG = "en"                 # "ja" | "en"（リリースは英語。仕様 2）
_LISTENERS: list = []


def set_lang(lang: str) -> None:
    global LANG
    if lang not in ("ja", "en") or lang == LANG:
        return
    LANG = lang
    for cb in list(_LISTENERS):
        cb()


def on_change(cb) -> None:
    if cb not in _LISTENERS:
        _LISTENERS.append(cb)


def off_change(cb) -> None:
    if cb in _LISTENERS:
        _LISTENERS.remove(cb)


def t(key: str, **kw) -> str:
    entry = STR.get(key)
    if entry is None:
        return key
    s = entry.get(LANG) or entry.get("ja") or key
    return s.format(**kw) if kw else s


STR: dict[str, dict[str, str]] = {
    # ---- app / window / menu ----
    "app.title": {"ja": "OLED 劣化シミュレータ (BI-sim)",
                  "en": "OLED Burn-in Simulator (BI-sim)"},
    "menu.file": {"ja": "ファイル", "en": "File"},
    "menu.seq.open": {"ja": "シーケンスを開く…", "en": "Open sequence…"},
    "menu.seq.save": {"ja": "シーケンスを保存", "en": "Save sequence"},
    "menu.seq.save_as": {"ja": "シーケンスに名前を付けて保存…", "en": "Save sequence as…"},
    "menu.recipe.load": {"ja": "レシピを読込…", "en": "Load recipe…"},
    "menu.recipe.save": {"ja": "選択レシピを保存…", "en": "Save selected recipe…"},
    "menu.lang": {"ja": "言語 / Language", "en": "言語 / Language"},
    "menu.lang.ja": {"ja": "日本語 (JP)", "en": "日本語 (JP)"},
    "menu.lang.en": {"ja": "English (EN)", "en": "English (EN)"},

    "status.ready": {"ja": "準備完了", "en": "Ready"},
    "status.seq_opened": {"ja": "シーケンスを開きました: {name}", "en": "Sequence opened: {name}"},
    "status.seq_saved": {"ja": "シーケンスを保存: {path}", "en": "Sequence saved: {path}"},
    "status.recipe_loaded": {"ja": "レシピを読込: {name}", "en": "Recipe loaded: {name}"},
    "status.recipe_saved": {"ja": "レシピを保存: {path}", "en": "Recipe saved: {path}"},
    "status.applied": {"ja": "ステップ設定を適用しました", "en": "Step config applied"},
    "status.saved": {"ja": "保存: {path}", "en": "Saved: {path}"},
    "status.stopped": {"ja": "停止しました（保存済み／再開可）", "en": "Stopped (saved / resumable)"},
    "status.stopped_discard": {"ja": "停止しました（破棄）", "en": "Stopped (discarded)"},
    "status.run_done": {"ja": "実行完了", "en": "Run complete"},
    "status.stop_dir_left": {
        "ja": "実行完了（停止フォルダ {dir} を削除できませんでした。エクスプローラー等で開いていれば閉じてください。空のフォルダは次にシーケンスを開いたときに削除します）",
        "en": "Run complete (could not delete the stop folder {dir}. Close it if it is open in Explorer etc.; the empty folder will be removed the next time the sequence is opened)"},
    "run.log.stop_dir_left": {
        "ja": "停止フォルダを削除できませんでした（フォルダが開かれている可能性）: {dir}",
        "en": "Could not delete the stop folder (it may be open): {dir}"},

    "dlg.stop_needs_save": {
        "ja": "停止状態はシーケンスに保存されます。保存先が未定です — 名前を付けて保存してください。",
        "en": "The stop state is stored in the sequence. No file yet — please save the sequence."},

    "dlg.seq_filter": {"ja": "シーケンス (*.seq.json)", "en": "Sequence (*.seq.json)"},
    "dlg.recipe_filter": {"ja": "レシピ (*.recipe.json)", "en": "Recipe (*.recipe.json)"},
    "dlg.err.title": {"ja": "エラー", "en": "Error"},
    "dlg.load_fail": {"ja": "読み込みに失敗しました:\n{msg}", "en": "Failed to load:\n{msg}"},
    "dlg.no_recipe": {"ja": "レシピが選択されていません。", "en": "No recipe selected."},

    # ---- tabs ----
    "tab.folders": {"ja": "① フォルダ設定", "en": "1. Folders"},
    "tab.steps": {"ja": "② 実行ステップ", "en": "2. Steps"},
    "tab.config": {"ja": "③ ステップ設定", "en": "3. Step config"},
    "tab.run": {"ja": "④ 実行", "en": "4. Run"},
    "tab.results": {"ja": "⑤ 結果", "en": "5. Results"},

    # ---- common ----
    "btn.browse": {"ja": "参照…", "en": "Browse…"},
    "btn.reload": {"ja": "再読込", "en": "Reload"},

    # ---- folders tab ----
    "folders.desc": {
        "ja": "各ファイルの入っているフォルダ。既定値は source/ の構成"
              "（dbi_common / dbi_input / dbi_conf / dbi_output）。"
              "③でファイルを選ぶと、その親フォルダがここへ反映されます。",
        "en": "Folders holding each file. Defaults follow the source/ layout "
              "(dbi_common / dbi_input / dbi_conf / dbi_output). Picking a file in "
              "tab 3 updates the matching folder here."},
    "folder.input_image": {"ja": "入力画像フォルダ", "en": "Input image folder"},
    "folder.heatmap": {"ja": "ヒートマップフォルダ", "en": "Heat map folder"},
    "folder.bcset": {"ja": "BC設定フォルダ", "en": "BC settings folder"},
    "folder.model": {"ja": "モデルパラメータフォルダ", "en": "Model parameter folder"},
    "folder.simconf": {"ja": "Sim条件フォルダ", "en": "Sim condition folder"},
    "folder.output": {"ja": "出力フォルダ", "en": "Output folder"},

    # ---- panel settings（①。フェーズF）----
    "panel.grp": {"ja": "パネル設定（シーケンスに1組）", "en": "Panel settings (one set per sequence)"},
    "panel.desc": {
        "ja": "劣化コアが使うパネルの情報です。機種ごとの値（劣化モデル）と、パネル1枚ごとの値（BC設定）に分けています。"
              "ファイルは上の「モデルパラメータフォルダ」「BC設定フォルダ」の中から選びます。"
              "CSV は「Excel で開く」で開いて直せます（選んでいるファイルをそのまま開きます。標準ファイルを残したいときは、"
              "先にエクスプローラーで複製して、その複製を選んでください）。Excel で保存すると自動で検査し直します。"
              "検査するのはキー名と行数・列数だけです。サブモデルで直すのは表の本体 DEG_2D_BC_IxDEG_* の行で、"
              "軸の行（DEG_2D_DEG_* は 1.0 から大きい順、DEG_2D_I_* は小さい順で最後が 1.0）は並びを崩さないでください。",
        "en": "Panel information used by the degradation core, split into per-panel-type values (degradation model) "
              "and per-panel values (BC settings). Files are picked from the model parameter / BC settings folders above. "
              "\"Open in Excel\" opens the selected file as is (to keep a standard file, copy it in Explorer first and pick "
              "the copy). Saving in Excel triggers a re-check automatically. The check covers key names and row/column "
              "counts only. In the sub model, edit the table rows DEG_2D_BC_IxDEG_*; keep the axis rows in order "
              "(DEG_2D_DEG_*: descending from 1.0, DEG_2D_I_*: ascending, ending at 1.0)."},
    "panel.grp.type": {"ja": "機種（劣化モデル：同じ機種で共通）",
                       "en": "Panel type (degradation model; common to a panel type)"},
    "panel.grp.unit": {"ja": "個体（BC設定：パネル1枚ごと）",
                       "en": "Individual panel (BC settings; per panel)"},
    "panel.sm": {"ja": "サブモデル（degparam_sm）", "en": "Sub model (degparam_sm)"},
    "panel.mm": {"ja": "マスターモデル（degparam_mm）", "en": "Master model (degparam_mm)"},
    "panel.bcset": {"ja": "BC設定（bcsetting）", "en": "BC settings (bcsetting)"},
    "panel.btn.open_excel": {"ja": "Excel で開く", "en": "Open in Excel"},
    "panel.btn.recheck": {"ja": "再検査", "en": "Re-check"},
    "panel.ok": {"ja": "✓ 使えます（{n} Band）", "en": "✓ OK ({n} bands)"},
    "panel.ng": {"ja": "✗ 使えません：\n{problems}", "en": "✗ Not usable:\n{problems}"},
    "panel.check.title": {"ja": "パネル設定ファイルの検査", "en": "Panel settings file check"},
    "panel.check.msg": {
        "ja": "{name} に問題があります：\n{problems}\n\n選択はそのままにします。直して保存すると自動で検査し直します。",
        "en": "{name} has problems:\n{problems}\n\nThe selection is kept. Saving the fixed file triggers a re-check."},
    "panel.open.title": {"ja": "Excel で開く", "en": "Open in Excel"},
    "panel.open.missing": {"ja": "ファイルがありません: {path}", "en": "File not found: {path}"},
    "panel.open.fail": {"ja": "開けませんでした: {path}", "en": "Could not open: {path}"},
    "panel.open.done": {"ja": "開きました: {path}（Excel で保存すると自動で検査し直します）",
                        "en": "Opened: {path} (saving in Excel triggers a re-check)"},
    "panel.recheck.auto": {"ja": "ファイルが変わったため検査し直しました: {names}",
                           "en": "File changed; re-checked: {names}"},
    "panel.err.run": {"ja": "パネル設定（①）を使えません。\n\n{msg}",
                      "en": "The panel settings (tab 1) cannot be used.\n\n{msg}"},
    "panel.err.step_bc": {"ja": "ステップ #{n} の BC設定の差し替え {name} を使えません:\n{problems}",
                          "en": "The BC-setting override {name} of step #{n} cannot be used:\n{problems}"},
    "panel.err.chain": {"ja": "初期ストレスが「前ステップ継承」「ステップを指定して継承」のステップは、継承元のステップと"
                              "同じ BC設定（個体）でなければ実行できません"
                              "（個体Aで劣化させたパネルを個体Bとして続けることになるため）。\n\n{items}",
                        "en": "A step whose initial stress is 'inherit prev' or 'inherit from step' must use the same "
                              "BC settings (panel unit) as its source step "
                              "(otherwise a panel aged as unit A would continue as unit B).\n\n{items}"},
    "panel.err.stepref": {"ja": "初期ストレスが「ステップを指定して継承」のステップで、継承元のステップが正しくありません。"
                                "③で継承元のステップを選び直してください。\n\n{items}",
                          "en": "The source step of a step whose initial stress is 'inherit from step' is not valid. "
                                "Choose the source step again in tab 3.\n\n{items}"},
    "panel.err.stepref_unset": {"ja": "ステップ #{n}：継承元が未指定（継承元のステップを削除した場合を含む）",
                                "en": "Step #{n}: no source step (including when the source step was deleted)"},
    "panel.err.stepref_later": {"ja": "ステップ #{n}：継承元がこのステップと同じか後ろのステップ",
                                "en": "Step #{n}: the source step is this step or a later step"},
    "panel.err.chain_item": {"ja": "ステップ #{n}：{a} → {b}", "en": "Step #{n}: {a} -> {b}"},

    # ---- steps tab ----
    "steps.seq_name": {"ja": "シーケンス名", "en": "Sequence name"},
    "steps.name_hint": {
        "ja": "⚠ シーケンス名・レシピ名は半角英数字を推奨。日本語などはファイル名で文字化けする場合があります"
              "（`_`・空白・記号は保存時に `-` へ変換）。シーケンス名は保存時にファイル名へ反映されます。",
        "en": "⚠ Use ASCII for sequence / recipe names. Non-ASCII may garble file names "
              "(`_`, spaces and symbols become `-` on save). The sequence name is written to the file name on save."},
    "steps.h.num": {"ja": "#", "en": "#"},
    "steps.h.nn": {"ja": "NN", "en": "NN"},
    "steps.h.name": {"ja": "レシピ名", "en": "Recipe name"},
    "steps.h.type": {"ja": "種別", "en": "Type"},
    "steps.h.input": {"ja": "入力画像", "en": "Input image"},
    "steps.h.heatmap": {"ja": "ヒートマップ", "en": "Heat map"},
    "steps.h.init": {"ja": "初期ストレス", "en": "Initial stress"},
    "steps.h.status": {"ja": "状態", "en": "Status"},
    "steps.btn.add": {"ja": "追加", "en": "Add"},
    "steps.btn.dup": {"ja": "複製", "en": "Duplicate"},
    "steps.btn.del": {"ja": "削除", "en": "Delete"},
    "steps.btn.up": {"ja": "↑", "en": "↑"},
    "steps.btn.down": {"ja": "↓", "en": "↓"},
    "steps.btn.edit": {"ja": "設定を編集 →", "en": "Edit config →"},
    "steps.note": {"ja": "ここは順序操作のみ。ファイル指定は③ステップ設定で行います。",
                   "en": "Order operations only. Assign files in tab 3 (Step config)."},
    "steps.nth": {"ja": "レシピ{n}", "en": "recipe{n}"},
    "steps.stops_reset.title": {"ja": "停止中のステップがあります", "en": "Stopped steps exist"},
    "steps.stops_reset.msg": {
        "ja": "次のステップが停止中です:\n{steps}\n\nステップの削除・複製・並べ替えをすると、ステップの番号がずれるため、"
              "停止状態は破棄されます（停止位置からの再開はできなくなり、保存した途中結果も削除されます）。\n\n続けますか？",
        "en": "The following steps are stopped:\n{steps}\n\nDeleting, duplicating or reordering steps shifts the step numbers, "
              "so the stop states will be discarded (resuming from the stop position will no longer be possible, "
              "and the saved partial results will be deleted).\n\nContinue?"},
    "steps.copy_suffix": {"ja": "-copy", "en": "-copy"},
    "steps.ref.title": {"ja": "継承元のステップ", "en": "Source step"},
    "steps.ref.lost": {"ja": "継承元のステップを削除したため、次のステップの継承元が未指定になりました。"
                             "③で継承元のステップを選び直してください。\n\nステップ #{nums}",
                       "en": "The source step was deleted, so the following steps no longer have a source step. "
                             "Choose the source step again in tab 3.\n\nStep #{nums}"},
    "steps.ref.later": {"ja": "次のステップの継承元が、そのステップと同じか後ろになりました（このままでは実行できません）。"
                              "③で継承元のステップを選び直すか、順番を戻してください。\n\nステップ #{nums}",
                        "en": "The source step of the following steps is now the step itself or a later step "
                              "(they cannot be run like this). Choose the source step again in tab 3, "
                              "or restore the order.\n\nStep #{nums}"},

    "kind.aging": {"ja": "Aging", "en": "Aging"},
    "kind.eval": {"ja": "PQ評価", "en": "PQ Eval"},
    "kind.unknown": {"ja": "―", "en": "—"},

    "init.none": {"ja": "なし", "en": "None"},
    "init.prev": {"ja": "前ステップ継承", "en": "Inherit prev"},
    "init.step": {"ja": "ステップを指定して継承", "en": "Inherit from step"},
    "init.file": {"ja": "ファイル指定", "en": "From files"},
    "init.step_n": {"ja": "ステップ #{n} を継承", "en": "Inherit step #{n}"},
    "init.step_unset": {"ja": "ステップを指定して継承（未指定）", "en": "Inherit from step (not set)"},

    "status.pending": {"ja": "未実行", "en": "Not run"},
    "status.running": {"ja": "実行中", "en": "Running"},
    "status.done": {"ja": "実行済", "en": "Done"},
    "status.stopped_row": {"ja": "停止", "en": "Stopped"},

    # ---- step config tab ----
    "cfg.none": {"ja": "ステップ未選択（②でレシピを追加してください）",
                 "en": "No step selected (add a recipe in tab 2)"},
    "cfg.head": {"ja": "レシピ #{n}（NN={nn}）の設定", "en": "Recipe #{n} (NN={nn}) config"},
    "cfg.name": {"ja": "レシピ名", "en": "Recipe name"},
    "cfg.input": {"ja": "入力画像", "en": "Input image"},
    "cfg.heatmap": {"ja": "ヒートマップ", "en": "Heat map"},
    "cfg.heatmap.fixed_cb": {"ja": "ヒートマップなし（パネル全面を固定温度）",
                             "en": "No heat map (fixed temperature, whole panel)"},
    "cfg.heatmap.fixed_unit": {"ja": "℃", "en": "degC"},
    "cfg.kind": {"ja": "ステップ種別", "en": "Step type"},
    "cfg.kind.note_aging": {
        "ja": "Aging：ストレスを貯めます。入力は動画・静止画のどちらでも可。"
              "静止画は同じ絵を fps=1 で繰り返します（1フレーム＝1秒×ACCEL_RATIO）。",
        "en": "Aging: accumulates stress. Input may be a movie or a still image. "
              "A still image is repeated at fps=1 (1 frame = 1 s x ACCEL_RATIO)."},
    "cfg.kind.note_eval": {
        "ja": "PQ評価：ストレスを貯めず、劣化後の見え方の画像・動画だけを作ります"
              "（入力は動画・静止画のどちらでも可）。温度（ヒートマップ／固定温度・TMP_L・TMP_H）と"
              "表示条件（DBV_NIT・DPK_ON・GADJ）を使います。ACCEL_RATIO・AGING_TIME は使いません。",
        "en": "PQ eval: does not accumulate stress; only renders how the degraded panel looks "
              "(movie or still image). Uses the temperature (heat map / fixed temperature, TMP_L, TMP_H) "
              "and the display conditions (DBV_NIT, DPK_ON, GADJ). ACCEL_RATIO and AGING_TIME are not used."},
    "cfg.size.title": {"ja": "画像サイズが違います", "en": "Image size mismatch"},
    "cfg.size.msg": {
        "ja": "選択した {sel}（{w}×{h}）は、シーケンスの基準サイズ（{rw}×{rh}）と違うため選択できません。\n\n"
              "基準：ステップ #{n}「{recipe}」の{field}（{name}）\n\n"
              "シーケンス内の画像（入力画像・ヒートマップ）は、動画・静止画を問わずすべて同じサイズにしてください。",
        "en": "The selected {sel} ({w}x{h}) differs from the sequence's reference size ({rw}x{rh}) "
              "and cannot be selected.\n\nReference: {field} of step #{n} \"{recipe}\" ({name})\n\n"
              "All images in a sequence (input images and heat maps), movies or stills, must have the same size."},
    "cfg.size.unreadable": {"ja": "画像・動画を読めませんでした: {name}",
                            "en": "Could not read the image/movie: {name}"},
    "cfg.grp.init": {"ja": "初期ストレス（Aging 再開）", "en": "Initial stress (resume aging)"},
    "cfg.model_csv": {"ja": "参照CSV: {name}", "en": "CSV: {name}"},
    "cfg.model_csv_none": {"ja": "参照CSV: （なし・インライン値）", "en": "CSV: (none, inline values)"},
    "cfg.btn.load_csv": {"ja": "CSVから読込", "en": "Load from CSV"},
    "cfg.btn.save_csv": {"ja": "CSVへ保存", "en": "Save to CSV"},
    "cfg.grp.sim": {"ja": "Sim条件", "en": "Sim conditions"},
    "cfg.sim_csv": {"ja": "参照CSV: {name}", "en": "CSV: {name}"},
    "cfg.sim_csv_none": {"ja": "参照CSV: （なし・インライン値）", "en": "CSV: (none, inline values)"},
    "cfg.accel": {"ja": "ACCEL_RATIO（加速）", "en": "ACCEL_RATIO (acceleration)"},
    "cfg.tmp_l": {"ja": "TMP_L [℃]", "en": "TMP_L [degC]"},
    "cfg.tmp_h": {"ja": "TMP_H [℃]", "en": "TMP_H [degC]"},
    "cfg.aging_time": {"ja": "AGING_TIME [秒]（目標Aging時間。0=無制限）",
                       "en": "AGING_TIME [s] (target aging time; 0 = unlimited)"},
    "cfg.dbv_nit": {"ja": "DBV_NIT [nit]（パネルの輝度設定）", "en": "DBV_NIT [nit] (panel brightness setting)"},
    "cfg.dpk_on": {"ja": "DPK_ON（DPK モード）", "en": "DPK_ON (DPK mode)"},
    "cfg.dpk_on.cb": {"ja": "ON", "en": "ON"},
    "cfg.gadj": {"ja": "GADJ（電流調整 ×倍）", "en": "GADJ (current adjustment, x)"},
    "cfg.grp.bc": {"ja": "BC設定（個体）の差し替え（任意。このステップだけ別の個体の BC設定で計算します）",
                   "en": "BC-settings (panel unit) override (optional; this step uses another unit's BC settings)"},
    "cfg.bc.cb": {"ja": "このステップだけ別の BC設定（個体）を使う", "en": "Use different BC settings (panel unit) for this step only"},
    "cfg.bc.base": {"ja": "差し替えなし：パネル設定（①）の BC設定 {name} を使います",
                    "en": "No override: uses the BC settings {name} of the panel settings (tab 1)"},
    "cfg.bc.note": {"ja": "個体ごとに比べるときは、そのステップの初期ストレスを「なし」にします。"
                          "「前ステップ継承」「ステップを指定して継承」のステップは、継承元のステップと同じ BC設定でなければ実行できません",
                    "en": "To compare panel units, set the initial stress of the step to 'none'. "
                          "A step that inherits stress (from the previous step or a chosen step) must use the same BC settings as its source step"},
    "cfg.init.file_r": {"ja": "初期 stat_r CSV", "en": "Initial stat_r CSV"},
    "cfg.init.file_g": {"ja": "初期 stat_g CSV", "en": "Initial stat_g CSV"},
    "cfg.init.file_b": {"ja": "初期 stat_b CSV", "en": "Initial stat_b CSV"},
    "cfg.grp.future": {"ja": "処理パイプライン（将来拡張・現在は無効）",
                       "en": "Processing pipeline (future, disabled)"},
    "cfg.pipe.bip": {"ja": "BIP 前処理", "en": "BIP pre-process"},
    "cfg.pipe.dbi": {"ja": "DBI 補正", "en": "DBI compensation"},
    "cfg.pipe.peak": {"ja": "ピーク輝度制御", "en": "Peak luminance control"},
    "cfg.pipe.ab": {"ja": "補正あり / なし を比較実行 (A/B)", "en": "Run with/without compensation (A/B)"},
    "cfg.btn.apply": {"ja": "この設定を適用", "en": "Apply"},
    "cfg.pv.input": {"ja": "入力画像", "en": "Input image"},
    "cfg.pv.heatmap": {"ja": "ヒートマップ画像", "en": "Heat map image"},
    "cfg.pv.heatmap_fixed": {"ja": "固定温度 {v:g}℃（ヒートマップなし）",
                             "en": "Fixed temperature {v:g}degC (no heat map)"},
    "cfg.pv.prev": {"ja": "前ステップの画像", "en": "Previous step image"},
    "cfg.pv.prev_named": {"ja": "前ステップの画像（{name}）", "en": "Previous step image ({name})"},
    "cfg.pv.none": {"ja": "（ステップ未選択）", "en": "(no step selected)"},
    "cfg.pv.first": {"ja": "（初回 / 継承なし）", "en": "(first / no inheritance)"},
    "cfg.pv.prev_notrun": {"ja": "前ステップ #{n} は未実行です", "en": "Previous step #{n} not run yet"},
    "cfg.pv.src": {"ja": "継承元（ステップ #{n}）の画像", "en": "Source step #{n} image"},
    "cfg.pv.src_named": {"ja": "継承元（ステップ #{n}）の画像（{name}）", "en": "Source step #{n} image ({name})"},
    "cfg.pv.src_notrun": {"ja": "継承元のステップ #{n} は未実行です", "en": "Source step #{n} not run yet"},
    "cfg.pv.src_unset": {"ja": "（継承元のステップが未指定です）", "en": "(source step not set)"},
    "cfg.init.step": {"ja": "継承元のステップ", "en": "Source step"},
    "cfg.init.step_unset": {"ja": "（選んでください）", "en": "(choose a step)"},
    "cfg.init.step_item": {"ja": "#{n}  {name}（{kind}）", "en": "#{n}  {name} ({kind})"},
    "cfg.init.step_none": {"ja": "このステップより前のステップがありません", "en": "There is no step before this step"},
    "cfg.init.step_note": {"ja": "選んだステップを実行した後のストレス（累積時間）から始めます。"
                                 "PQ評価のステップはストレスを変えないので、Aging のステップを選べば、"
                                 "その Aging の後に別の PQ評価を枝分かれして行えます。",
                           "en": "Starts from the stress (accumulated time) after the chosen step. "
                                 "A PQ Eval step does not change the stress, so by choosing an Aging step "
                                 "you can branch another PQ evaluation off after that Aging."},
    "cfg.err.title": {"ja": "入力エラー", "en": "Input error"},
    "cfg.err.model": {"ja": "モデルパラメータ表に数値でない値があります。",
                      "en": "The model parameter table contains non-numeric values."},
    "cfg.load_fail.title": {"ja": "読込失敗", "en": "Load failed"},
    "cfg.load_fail.msg": {"ja": "CSV を読めませんでした。", "en": "Could not read the CSV."},
    "cfg.dlg.stress_csv": {"ja": "ストレスCSV", "en": "Stress CSV"},
    "cfg.dlg.model_csv": {"ja": "モデルパラメータCSV", "en": "Model parameter CSV"},
    "cfg.dlg.sim_csv": {"ja": "Sim条件CSV", "en": "Sim condition CSV"},

    # ---- run tab ----
    "run.btn.all": {"ja": "▶ 全ステップ実行", "en": "▶ Run all steps"},
    "run.btn.sel": {"ja": "▶ 選択ステップのみ実行", "en": "▶ Run selected step"},
    "run.sel_which": {"ja": "実行するステップ", "en": "Step to run"},
    "run.movie_info": {
        "ja": "動画: {frames}フレーム @ {fps:.2f}fps（ネイティブ長さ {native}）\n"
              "ACCEL_RATIO={accel} → 1周回のAging時間 = {accel_time}\n"
              "設定中の AGING_TIME = {target} → {verdict}",
        "en": "Movie: {frames} frames @ {fps:.2f}fps (native length {native})\n"
              "ACCEL_RATIO={accel} -> 1 pass = {accel_time} of aging time\n"
              "Current AGING_TIME = {target} -> {verdict}"},
    "run.movie_info.unlimited_value": {"ja": "0（無制限）", "en": "0 (unlimited)"},
    "run.movie_info.verdict_unlimited": {"ja": "無制限（1周回のみ実行）",
                                         "en": "unlimited (single pass only)"},
    "run.movie_info.verdict_truncate": {"ja": "1周回の途中で打ち切り（約{n}フレームで終了）",
                                        "en": "truncates partway through 1 pass (~{n} frames)"},
    "run.movie_info.verdict_loop": {"ja": "周回連結（約{n}周回ぶん、約{frames}フレーム）",
                                    "en": "loops (~{n} passes, ~{frames} frames)"},
    "run.movie_info_eval": {"ja": "PQ評価ステップ：Aging しない（累積ストレスは変わりません）",
                            "en": "PQ eval step: no aging (accumulated stress is unchanged)"},
    "run.movie_info_still_aging": {
        "ja": "静止画Aging: 同じ絵を fps=1 で繰り返し（1フレーム = 1秒 × ACCEL_RATIO {accel} = {accel_time}）\n"
              "設定中の AGING_TIME = {target} → 約{frames}フレーム",
        "en": "Still-image aging: repeats the image at fps=1 (1 frame = 1 s x ACCEL_RATIO {accel} = {accel_time})\n"
              "Current AGING_TIME = {target} -> ~{frames} frames"},
    "run.movie_info_still_aging.zero": {"ja": "0（1フレームのみ）", "en": "0 (single frame)"},
    "run.movie_info_none": {"ja": "（入力ファイル未設定）", "en": "(input file not set)"},
    "run.btn.pause": {"ja": "❚❚ 中断", "en": "❚❚ Pause"},
    "run.btn.resume": {"ja": "▶ 再開", "en": "▶ Resume"},
    "run.btn.stop": {"ja": "■ 停止（保存確認）", "en": "■ Stop (save prompt)"},
    "run.btn.resume_stop": {"ja": "▶↻ 停止位置から再開", "en": "▶↻ Resume from stop"},
    "run.idle": {"ja": "待機中", "en": "Idle"},
    "run.dash": {"ja": "―", "en": "—"},
    "run.calc_time": {"ja": "計算時間: {s:.1f} s", "en": "Compute time: {s:.1f} s"},
    "run.aging_time": {"ja": "Aging時間（加速込み）: {v}", "en": "Aging time (accelerated): {v}"},
    "run.preview": {"ja": "処理中フレーム（劣化後）", "en": "Processing frame (degraded)"},
    "run.log.start": {"ja": "=== 実行開始（{n} ステップ）===", "en": "=== Run start ({n} steps) ==="},
    "run.step": {"ja": "ステップ {i}/{n} : {name}", "en": "Step {i}/{n} : {name}"},
    "run.frame": {"ja": "フレーム {f}/{ft}", "en": "Frame {f}/{ft}"},
    "run.state.paused": {"ja": "中断中（再開できます）", "en": "Paused (resume available)"},
    "run.state.stopped": {"ja": "停止しました", "en": "Stopped"},
    "run.state.done": {"ja": "完了", "en": "Done"},
    "run.state.err": {"ja": "エラー終了", "en": "Error"},
    "run.log.stopped": {"ja": "=== 停止 ===", "en": "=== Stopped ==="},
    "run.log.done": {"ja": "=== 完了 ===", "en": "=== Done ==="},
    "run.log.err": {"ja": "!! エラー: {msg}", "en": "!! Error: {msg}"},
    "run.msg.title": {"ja": "実行", "en": "Run"},
    "run.msg.nosteps": {"ja": "レシピがありません。", "en": "No recipes."},
    "run.msg.unset": {"ja": "レシピ #{n} の入力画像 / ヒートマップが未設定です。",
                      "en": "Recipe #{n}: input image / heat map not set."},
    "run.msg.no_resume": {"ja": "選択したステップに再開できる停止結果がありません。",
                          "en": "The selected step has no resumable stopped result."},
    "run.resume.title": {"ja": "停止位置から再開", "en": "Resume from stop"},
    "run.resume.msg": {"ja": "「{name}」をフレーム {f}/{ft} から再開します。\n"
                             "累積 Aging 時間: {aging}",
                       "en": "Resume \"{name}\" from frame {f}/{ft}.\n"
                             "Accumulated aging time: {aging}"},
    "run.log.resume": {"ja": "停止位置から再開: {name}（フレーム {f}）", "en": "Resume from stop: {name} (frame {f})"},
    "run.save.title": {"ja": "停止 — 出力の保存", "en": "Stop — save output"},
    "run.save.msg": {"ja": "ステップ「{name}」を {f} フレームで停止しました。\n"
                           "ここまでの結果をファイルに保存しますか？\n"
                           "（保存名には日時が付きます。後で読み込んで継続できます）",
                     "en": "Step \"{name}\" stopped at frame {f}.\n"
                           "Save the partial result to files?\n"
                           "(A timestamp is appended; you can reload it later to continue.)"},

    # ---- results tab ----
    "res.idx": {"ja": "表示するステップ", "en": "Step to show"},
    "res.sub.preview": {"ja": "劣化後プレビュー", "en": "Degraded preview"},
    "res.sub.deg": {"ja": "輝度残存率マップ", "en": "Lum. residual map"},
    "res.sub.stat": {"ja": "累積時間マップ", "en": "Accumulated-time map"},
    "res.sub.ts": {"ja": "時系列", "en": "Time series"},
    "res.sub.ab": {"ja": "A/B比較", "en": "A/B compare"},
    "res.preview.title": {"ja": "劣化後", "en": "Degraded"},
    "res.frame": {"ja": "フレーム {v}", "en": "Frame {v}"},
    "res.frame_aging": {"ja": "フレーム {v}（Aging {aging}、累積込み）",
                        "en": "Frame {v} (aging {aging}, cumulative)"},
    "res.ab.note": {"ja": "補正あり / なし の A/B 比較 —— 将来拡張（現在は無効）",
                    "en": "A/B compare with/without compensation — future (disabled)"},
    "res.ts.note": {"ja": "時系列の表示内容はアルゴリズム担当者間で継続検討中。"
                          "現状は白紙の軸のみ表示します。",
                    "en": "Time-series content is still under discussion by the algorithm owners. "
                          "For now only blank axes are shown."},
    "res.ts.x": {"ja": "時間", "en": "time"},
    "res.ts.y": {"ja": "（未定）", "en": "(TBD)"},
    "res.none": {"ja": "（結果なし）", "en": "(no results)"},

    "map.view": {"ja": "表示", "en": "View"},
    "map.ch.r": {"ja": "R", "en": "R"},
    "map.ch.g": {"ja": "G", "en": "G"},
    "map.ch.b": {"ja": "B", "en": "B"},
    "map.ch.rgb": {"ja": "RGB合成", "en": "RGB composite"},
    "map.hover.none": {"ja": "カーソル値: ―", "en": "Cursor: —"},
    "map.stats.none": {"ja": "統計: ―", "en": "Stats: —"},
    "map.none": {"ja": "（結果なし）", "en": "(no results)"},
    "map.csv_fail": {"ja": "（CSV読込失敗）", "en": "(CSV load failed)"},
    # 輝度残存率マップ：表示する量の切り替え（フェーズF 5-4）
    "map.deg.mode": {"ja": "表示する量", "en": "Quantity"},
    "map.deg.deg1": {"ja": "deg1（基準電流密度）", "en": "deg1 (ref. current density)"},
    "map.deg.deg2": {"ja": "deg2（サブモデル）", "en": "deg2 (sub model)"},
    "map.deg.deg12": {"ja": "deg1×deg2（画像にかけた値）", "en": "deg1×deg2 (applied to image)"},
    "map.deg.no_deg2": {"ja": "この結果には deg2 がありません（フェーズF より前の停止結果）。deg2・deg1×deg2 は表示できません",
                        "en": "This result has no deg2 (a stop result from before Phase F); "
                              "deg2 and deg1×deg2 are not available."},
    "map.label.deg1": {"ja": "輝度残存率 deg1（基準電流密度）", "en": "lum. residual deg1 (ref. current density)"},
    "map.label.deg2": {"ja": "輝度残存率 deg2（サブモデル）", "en": "lum. residual deg2 (sub model)"},
    "map.label.deg12": {"ja": "輝度残存率 deg1×deg2（画像にかけた値）",
                        "en": "lum. residual deg1×deg2 (applied to image)"},
    "map.note.deg1": {"ja": "deg1：基準電流密度での輝度残存率（1-劣化率）。別の画像の結果どうしの比較にはこれを使います",
                      "en": "deg1: lum. residual (1-degradation) at the reference current density. "
                            "Use this to compare results of different images."},
    "map.note.deg2": {"ja": "deg2：サブモデルの輝度残存率（表示している画像の電流密度による分）。動画は最後のフレームの値",
                      "en": "deg2: lum. residual from the sub model (due to the current density of the shown image). "
                            "For a movie, the value at the last frame."},
    "map.note.deg12": {"ja": "deg1×deg2：画像にかけた輝度残存率。Aging ステップでは最後のフレームで足されたストレスの分だけ、"
                             "画像にかけた値とわずかにずれます（一致するのは PQ評価で A=0 のとき）",
                       "en": "deg1×deg2: lum. residual applied to the image. In an Aging step it differs slightly "
                             "from the applied value by the stress added in the last frame "
                             "(they match for a PQ-evaluation step with A=0)."},
    "map.note.black": {"ja": "黒の画素（最後に処理した入力フレームでその色が 0。R/G/B 合計 {n} 画素）は灰色で表示し、"
                             "表示範囲と統計から除いています",
                       "en": "Black pixels (value 0 in the last processed input frame; {n} in R/G/B total) "
                             "are shown in gray and excluded from the range and statistics."},
    "map.note.black_none": {"ja": "この結果には黒の画素の情報がありません（除かずに表示しています）",
                            "en": "No black-pixel information for this result (shown as is)."},
    "map.hover.black": {"ja": "（黒の画素）", "en": " (black pixel)"},
    "map.stats.black": {"ja": "　（黒の画素 {n} 個を除く）", "en": "  (excluding {n} black pixels)"},
    "map.degscale.unit": {"ja": "0 〜 1（1 超は 1）", "en": "0 to 1 (>1 shown as 1)"},
    "map.degscale.minmax": {"ja": "面内最小 〜 面内最大", "en": "in-plane min to max"},
    "map.deg.range_mm": {"ja": "面内最小〜最大で正規化: 明＝劣化少 ({lo} 〜 {v})",
                         "en": "normalized (in-plane min to max): bright = less degraded ({lo} to {v})"},
    "map.deg.range_rgb_mm": {"ja": "R/G/B各色毎に面内最小〜最大で正規化: 明＝劣化少（R {r}, G {g}, B {b}）",
                             "en": "normalized (each of R/G/B by its in-plane min to max): "
                                   "bright = less degraded (R {r}, G {g}, B {b})"},
    "map.label.stat": {"ja": "累積時間", "en": "accum. time"},
    "map.range01": {"ja": "明＝劣化少 (0–1、1 超は 1 として表示)", "en": "bright = less degraded (0-1, >1 shown as 1)"},
    "map.rangev": {"ja": "正規化・反転表示: 暗＝累積大 (max {v})",
                   "en": "normalized & inverted: dark = more accumulated (max {v})"},
    "map.rangev_rgb": {"ja": "正規化・反転表示（R/G/B各色毎に最大値で正規化）: 暗＝累積大"
                             "（max R={r}, G={g}, B={b}）",
                       "en": "normalized & inverted (each of R/G/B by its own max): "
                             "dark = more accumulated (max R={r}, G={g}, B={b})"},
    "map.scale": {"ja": "スケール", "en": "Scale"},
    "map.scale.zero": {"ja": "0 〜 面内最大", "en": "0 to in-plane max"},
    "map.scale.minmax": {"ja": "面内最小 〜 面内最大", "en": "in-plane min to max"},
    "map.rangev_mm": {"ja": "面内最小〜最大で正規化・反転表示: 暗＝累積大 ({lo} 〜 {v})",
                      "en": "normalized (in-plane min to max) & inverted: dark = more accumulated ({lo} to {v})"},
    "map.rangev_rgb_mm": {"ja": "R/G/B各色毎に面内最小〜最大で正規化・反転表示: 暗＝累積大"
                                "（R {r}, G {g}, B {b}）",
                          "en": "normalized (each of R/G/B by its own in-plane min to max) & inverted: "
                                "dark = more accumulated (R {r}, G {g}, B {b})"},
    # 見出しは2行（1行目＝何のマップか、2行目＝表示範囲）。1行だと英語表示で左右が切れていた（10/28）
    "map.title.ch": {"ja": "#{idx} {label} {ch}\n{rng}", "en": "#{idx} {label} {ch}\n{rng}"},
    "map.title.rgb": {"ja": "#{idx} {label} RGB合成\n{rng}",
                      "en": "#{idx} {label} RGB composite\n{rng}"},
    "map.hover.ch": {"ja": "カーソル: (x={x}, y={y})  {ch} = {v:.4f}",
                     "en": "Cursor: (x={x}, y={y})  {ch} = {v:.4f}"},
    "map.hover.rgb": {"ja": "カーソル: (x={x}, y={y})  {vals}",
                      "en": "Cursor: (x={x}, y={y})  {vals}"},
    "map.stats.ch": {"ja": "{ch}: min {mn:.4g} / max {mx:.4g} / mean {me:.4g}",
                     "en": "{ch}: min {mn:.4g} / max {mx:.4g} / mean {me:.4g}"},

    # ---- widgets ----
    "img.none": {"ja": "（画像なし）", "en": "(no image)"},
}
