import flet as ft
import random
import json
from datetime import date

# ── Цвета ────────────────────────────────────────────────────────────────────
PRIMARY   = "#5E60CE"
P_DARK    = "#4B4DB8"
SUCCESS   = "#22C55E"
DANGER    = "#EF4444"
ACCENT    = "#48CAE4"
BG        = "#F0F2FF"
SURFACE   = "#FFFFFF"
T_DARK    = "#1E1B4B"
T_MUTED   = "#6B7280"
SHADOW    = "#1E1B4B26"
SHADOW_S  = "#00000012"

TODAY = str(date.today())


def btn(label, icon_name, on_click, bg=PRIMARY, expand=False, height=52, fg=SURFACE):
    return ft.Container(
        content=ft.Row(
            controls=[
                ft.Icon(icon_name, color=fg, size=18),
                ft.Text(label, color=fg, size=15, weight=ft.FontWeight.W_600),
            ],
            alignment=ft.MainAxisAlignment.CENTER,
            spacing=8, tight=True,
        ),
        bgcolor=bg, border_radius=14,
        height=height, expand=expand,
        alignment=ft.Alignment(0, 0),
        on_click=on_click,
        animate=ft.Animation(120, ft.AnimationCurve.EASE_OUT),
    )


def main(page: ft.Page):
    page.title = "FlashCards — Умные карточки"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.bgcolor = BG
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    page.padding = 0

    # ── Хранилище через client_storage (работает на Android/iOS/Web/Desktop) ──
    def load():
        try:
            cards_raw = page.client_storage.get("fc_cards")
            stats_raw = page.client_storage.get("fc_stats")
            cards = json.loads(cards_raw) if cards_raw else []
            stats = json.loads(stats_raw) if stats_raw else {}
            return {"cards": cards, "stats": stats}
        except Exception:
            return {"cards": [], "stats": {}}

    def save(data):
        try:
            page.client_storage.set(
                "fc_cards",
                json.dumps(data.get("cards", []), ensure_ascii=False)
            )
            page.client_storage.set(
                "fc_stats",
                json.dumps(data.get("stats", {}), ensure_ascii=False)
            )
        except Exception:
            pass

    db = load()
    if "cards" not in db: db["cards"] = []
    if "stats" not in db: db["stats"] = {}

    cards = db["cards"]
    stats = db["stats"]

    cur_idx    = [-1]
    active_tab = [0]

    # ── Toast ─────────────────────────────────────────────────────────────────
    def toast(msg, error=False):
        page.snack_bar = ft.SnackBar(
            content=ft.Text(msg, color=SURFACE, weight=ft.FontWeight.W_500),
            bgcolor=DANGER if error else PRIMARY, open=True,
        )
        page.update()

    # ── Категории ─────────────────────────────────────────────────────────────
    CATEGORIES = ["Все", "Языки", "Наука", "История", "Другое"]
    selected_cat = ["Все"]

    def filtered_cards():
        if selected_cat[0] == "Все":
            return list(range(len(cards)))
        return [i for i, c in enumerate(cards) if c.get("category") == selected_cat[0]]

    # ════════════════════════════════════════════════════════════════════════
    #  ЭКРАН 0 — УЧИТЬ
    # ════════════════════════════════════════════════════════════════════════
    study_term     = ft.Text("Нажмите «Далее»", size=24, weight=ft.FontWeight.BOLD,
                              color=T_DARK, text_align=ft.TextAlign.CENTER)
    study_def      = ft.Text("", size=17, color=PRIMARY,
                              text_align=ft.TextAlign.CENTER, italic=True)
    study_hint     = ft.Text("Нажмите «Показать ответ»", size=12,
                              color=T_MUTED, text_align=ft.TextAlign.CENTER)
    study_cat_lbl  = ft.Text("", size=11, color=T_MUTED,
                              text_align=ft.TextAlign.CENTER)
    study_progress = ft.Text("", size=13, color=T_MUTED)

    answer_row   = ft.Row(visible=False, spacing=12, controls=[])
    show_btn_row = ft.Row(spacing=12, controls=[])

    def record(correct: bool):
        if TODAY not in stats:
            stats[TODAY] = {"correct": 0, "wrong": 0}
        if correct:
            stats[TODAY]["correct"] += 1
        else:
            stats[TODAY]["wrong"] += 1
        db["stats"] = stats
        save(db)

    def next_card(e=None):
        pool = filtered_cards()
        if not pool:
            study_term.value     = "Нет карточек"
            study_def.value      = "Добавьте карточки или смените категорию"
            study_hint.value     = ""
            study_cat_lbl.value  = ""
            answer_row.visible   = False
            show_btn_row.visible = True
        else:
            cur_idx[0] = random.choice(pool)
            c = cards[cur_idx[0]]
            study_term.value     = c["term"]
            study_def.value      = ""
            study_hint.value     = "Нажмите «Показать ответ»"
            study_cat_lbl.value  = f"📂 {c.get('category','Другое')}"
            answer_row.visible   = False
            show_btn_row.visible = True
        update_progress()
        page.update()

    def show_answer(e):
        if cur_idx[0] >= 0 and cards:
            study_def.value      = cards[cur_idx[0]]["definition"]
            study_hint.value     = ""
            answer_row.visible   = True
            show_btn_row.visible = False
            page.update()

    def mark_correct(e):
        record(True)
        next_card()

    def mark_wrong(e):
        record(False)
        next_card()

    def update_progress():
        t = stats.get(TODAY, {})
        c, w = t.get("correct", 0), t.get("wrong", 0)
        study_progress.value = f"Сегодня: ✓{c}  ✗{w}  Всего: {c+w}"

    show_btn_row.controls = [
        btn("Показать ответ", ft.Icons.VISIBILITY_ROUNDED, show_answer, bg=ACCENT, expand=True),
    ]
    answer_row.controls = [
        btn("Знаю ✓",    ft.Icons.CHECK_CIRCLE_ROUNDED, mark_correct, bg=SUCCESS, expand=True),
        btn("Не знаю ✗", ft.Icons.CANCEL_ROUNDED,       mark_wrong,   bg=DANGER,  expand=True),
    ]

    cat_chips = ft.Row(scroll=ft.ScrollMode.AUTO, spacing=8)

    def make_cat_click(cat):
        def handler(e):
            selected_cat[0] = cat
            refresh_cat_chips()
            next_card()
        return handler

    def refresh_cat_chips():
        cat_chips.controls.clear()
        for cat in CATEGORIES:
            active = selected_cat[0] == cat
            cat_chips.controls.append(
                ft.Container(
                    content=ft.Text(cat, size=12,
                                    color=SURFACE if active else T_DARK,
                                    weight=ft.FontWeight.W_500),
                    bgcolor=PRIMARY if active else SURFACE,
                    border_radius=20,
                    padding=ft.Padding(left=14, top=6, right=14, bottom=6),
                    on_click=make_cat_click(cat),
                    shadow=ft.BoxShadow(blur_radius=4, color=SHADOW_S, offset=ft.Offset(0, 2)),
                )
            )

    refresh_cat_chips()

    study_card = ft.Container(
        content=ft.Column(
            controls=[study_cat_lbl, study_term, study_def, study_hint],
            alignment=ft.MainAxisAlignment.CENTER,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=12,
        ),
        height=230,
        padding=ft.Padding(left=24, top=24, right=24, bottom=24),
        bgcolor=SURFACE, border_radius=24,
        shadow=ft.BoxShadow(blur_radius=24, color=SHADOW, offset=ft.Offset(0, 8)),
    )

    study_screen = ft.Column(
        visible=True,
        controls=[
            ft.Row(
                controls=[
                    ft.Text("Учить", size=22, weight=ft.FontWeight.BOLD, color=T_DARK),
                    ft.Container(expand=True),
                    study_progress,
                ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            ),
            cat_chips,
            ft.Container(height=4),
            study_card,
            ft.Container(height=12),
            show_btn_row,
            answer_row,
            ft.Container(height=4),
            ft.Row(
                controls=[btn("Пропустить", ft.Icons.SKIP_NEXT_ROUNDED, next_card,
                              bg="#E0E0E0", fg=T_DARK)],
            ),
        ],
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        spacing=10,
    )

    # ════════════════════════════════════════════════════════════════════════
    #  ЭКРАН 1 — СТАТИСТИКА
    # ════════════════════════════════════════════════════════════════════════
    stats_content = ft.Column(spacing=12, scroll=ft.ScrollMode.AUTO)

    def pct_bar(label, value, total, color):
        pct = (value / total * 100) if total else 0
        return ft.Column(
            spacing=4,
            controls=[
                ft.Row(controls=[
                    ft.Text(label, size=13, color=T_DARK, weight=ft.FontWeight.W_500),
                    ft.Container(expand=True),
                    ft.Text(f"{value}  ({pct:.0f}%)", size=13, color=T_MUTED),
                ]),
                ft.Container(
                    content=ft.Container(
                        width=pct * 3.4,
                        height=10,
                        bgcolor=color,
                        border_radius=6,
                    ),
                    height=10,
                    bgcolor="#E5E7EB",
                    border_radius=6,
                ),
            ]
        )

    def _stat_box(value, label, color):
        return ft.Container(
            content=ft.Column([
                ft.Text(value, size=26, weight=ft.FontWeight.BOLD, color=color,
                        text_align=ft.TextAlign.CENTER),
                ft.Text(label, size=11, color=T_MUTED, text_align=ft.TextAlign.CENTER),
            ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=2),
            expand=True, bgcolor=BG, border_radius=14,
            padding=ft.Padding(left=8, top=14, right=8, bottom=14),
        )

    def build_stats():
        stats_content.controls.clear()
        total_cards = len(cards)
        all_correct = sum(v.get("correct", 0) for v in stats.values())
        all_wrong   = sum(v.get("wrong",   0) for v in stats.values())
        all_total   = all_correct + all_wrong

        stats_content.controls.append(
            ft.Container(
                content=ft.Column([
                    ft.Text("Общая статистика", size=16, weight=ft.FontWeight.BOLD, color=T_DARK),
                    ft.Container(height=8),
                    ft.Row([
                        _stat_box(str(total_cards), "карточек", PRIMARY),
                        _stat_box(str(all_correct), "правильно", SUCCESS),
                        _stat_box(str(all_wrong),   "ошибок",   DANGER),
                    ], spacing=10),
                    ft.Container(height=12),
                    pct_bar("Правильно", all_correct, all_total, SUCCESS),
                    ft.Container(height=4),
                    pct_bar("Ошибки",   all_wrong,   all_total, DANGER),
                ]),
                bgcolor=SURFACE, border_radius=20,
                padding=ft.Padding(left=20, top=20, right=20, bottom=20),
                shadow=ft.BoxShadow(blur_radius=10, color=SHADOW_S, offset=ft.Offset(0, 3)),
            )
        )

        days = sorted(stats.keys())[-7:]
        if days:
            stats_content.controls.append(
                ft.Text("История по дням", size=15, weight=ft.FontWeight.BOLD, color=T_DARK)
            )
            for d in reversed(days):
                c = stats[d].get("correct", 0)
                w = stats[d].get("wrong",   0)
                stats_content.controls.append(
                    ft.Container(
                        content=ft.Row([
                            ft.Text(d, size=13, color=T_MUTED, expand=True),
                            ft.Text(f"✓ {c}", size=13, color=SUCCESS, weight=ft.FontWeight.W_600),
                            ft.Container(width=12),
                            ft.Text(f"✗ {w}", size=13, color=DANGER,  weight=ft.FontWeight.W_600),
                            ft.Container(width=12),
                            ft.Text(f"{c+w} всего", size=12, color=T_MUTED),
                        ]),
                        bgcolor=SURFACE, border_radius=14,
                        padding=ft.Padding(left=16, top=12, right=16, bottom=12),
                        shadow=ft.BoxShadow(blur_radius=6, color=SHADOW_S, offset=ft.Offset(0, 2)),
                    )
                )

        cat_stat: dict = {}
        for c in cards:
            cat = c.get("category", "Другое")
            cat_stat[cat] = cat_stat.get(cat, 0) + 1

        if cat_stat:
            stats_content.controls.append(
                ft.Text("Карточки по категориям", size=15, weight=ft.FontWeight.BOLD, color=T_DARK)
            )
            for cat, cnt in sorted(cat_stat.items(), key=lambda x: -x[1]):
                stats_content.controls.append(
                    ft.Container(
                        content=ft.Row([
                            ft.Text(f"📂 {cat}", size=13, color=T_DARK, expand=True),
                            ft.Container(
                                content=ft.Text(str(cnt), size=12, color=SURFACE,
                                                weight=ft.FontWeight.BOLD),
                                bgcolor=PRIMARY, border_radius=10,
                                padding=ft.Padding(left=10, top=4, right=10, bottom=4),
                            ),
                        ]),
                        bgcolor=SURFACE, border_radius=14,
                        padding=ft.Padding(left=16, top=12, right=16, bottom=12),
                        shadow=ft.BoxShadow(blur_radius=6, color=SHADOW_S, offset=ft.Offset(0, 2)),
                    )
                )

    build_stats()

    stats_screen = ft.Column(
        visible=False,
        controls=[
            ft.Text("Статистика", size=22, weight=ft.FontWeight.BOLD, color=T_DARK),
            ft.Container(height=4),
            ft.Container(content=stats_content, expand=True),
        ],
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        expand=True, spacing=6,
    )

    # ════════════════════════════════════════════════════════════════════════
    #  ЭКРАН 2 — ВСЕ КАРТОЧКИ
    # ════════════════════════════════════════════════════════════════════════
    cards_list   = ft.Column(spacing=10, scroll=ft.ScrollMode.AUTO)
    counter_text = ft.Text(f"{len(cards)} карточек", size=13,
                            color=T_MUTED, weight=ft.FontWeight.W_500)

    def refresh_counter():
        counter_text.value = f"{len(cards)} карточек"

    def build_cards_list():
        cards_list.controls.clear()
        if not cards:
            cards_list.controls.append(
                ft.Container(
                    content=ft.Text("Карточек пока нет.\nДобавьте первую!",
                                    text_align=ft.TextAlign.CENTER,
                                    color=T_MUTED, size=15),
                    padding=40, alignment=ft.Alignment(0, 0),
                )
            )
        else:
            for i, card in enumerate(cards):
                def make_del(idx):
                    def handler(e):
                        cards.pop(idx)
                        db["cards"] = cards
                        save(db)
                        refresh_counter()
                        build_cards_list()
                        toast("Карточка удалена")
                        page.update()
                    return handler

                cards_list.controls.append(
                    ft.Container(
                        content=ft.Row([
                            ft.Column([
                                ft.Text(card["term"], weight=ft.FontWeight.BOLD,
                                        color=T_DARK, size=15),
                                ft.Text(card["definition"], color=T_MUTED, size=13,
                                        max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
                                ft.Text(f"📂 {card.get('category','Другое')}",
                                        size=11, color=PRIMARY),
                            ], expand=True, spacing=2),
                            ft.Container(
                                content=ft.Icon(ft.Icons.DELETE_OUTLINE_ROUNDED,
                                                color=DANGER, size=22),
                                on_click=make_del(i),
                                border_radius=8,
                                padding=ft.Padding(left=8, top=8, right=8, bottom=8),
                            ),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER),
                        bgcolor=SURFACE, border_radius=16,
                        padding=ft.Padding(left=18, top=14, right=8, bottom=14),
                        shadow=ft.BoxShadow(blur_radius=10, color=SHADOW_S,
                                             offset=ft.Offset(0, 3)),
                    )
                )

    build_cards_list()

    list_screen = ft.Column(
        visible=False,
        controls=[
            ft.Row([
                ft.Text("Карточки", size=22, weight=ft.FontWeight.BOLD, color=T_DARK),
                ft.Container(expand=True),
                counter_text,
            ]),
            ft.Container(height=4),
            ft.Container(content=cards_list, expand=True),
        ],
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        expand=True, spacing=4,
    )

    # ════════════════════════════════════════════════════════════════════════
    #  ЭКРАН 3 — ДОБАВИТЬ
    # ════════════════════════════════════════════════════════════════════════
    tf_term = ft.TextField(
        label="Термин", hint_text="Слово или понятие",
        border_color=PRIMARY, focused_border_color=PRIMARY, border_radius=14,
        text_style=ft.TextStyle(color=T_DARK),
        label_style=ft.TextStyle(color=T_MUTED),
    )
    tf_def = ft.TextField(
        label="Определение / Перевод", hint_text="Объяснение или перевод",
        multiline=True, min_lines=2, max_lines=4,
        border_color=PRIMARY, focused_border_color=PRIMARY, border_radius=14,
        text_style=ft.TextStyle(color=T_DARK),
        label_style=ft.TextStyle(color=T_MUTED),
    )

    selected_new_cat = ["Другое"]
    cat_selector_row = ft.Row(scroll=ft.ScrollMode.AUTO, spacing=8)

    def make_cat_sel(cat):
        def handler(e):
            selected_new_cat[0] = cat
            refresh_cat_selector()
            page.update()
        return handler

    def refresh_cat_selector():
        cat_selector_row.controls.clear()
        for cat in CATEGORIES[1:]:
            active = selected_new_cat[0] == cat
            cat_selector_row.controls.append(
                ft.Container(
                    content=ft.Text(cat, size=12,
                                    color=SURFACE if active else T_DARK,
                                    weight=ft.FontWeight.W_500),
                    bgcolor=PRIMARY if active else SURFACE,
                    border_radius=20,
                    padding=ft.Padding(left=14, top=6, right=14, bottom=6),
                    on_click=make_cat_sel(cat),
                    shadow=ft.BoxShadow(blur_radius=4, color=SHADOW_S, offset=ft.Offset(0, 2)),
                )
            )

    refresh_cat_selector()

    def add_card(e):
        t = (tf_term.value or "").strip()
        d = (tf_def.value  or "").strip()
        if not t or not d:
            toast("Заполните оба поля!", error=True)
            return
        cards.append({
            "term":       t,
            "definition": d,
            "category":   selected_new_cat[0],
            "added":      TODAY,
        })
        db["cards"] = cards
        save(db)
        tf_term.value = ""
        tf_def.value  = ""
        refresh_counter()
        build_cards_list()
        toast(f'✓ Добавлено в «{selected_new_cat[0]}»')
        page.update()

    add_screen = ft.Column(
        visible=False,
        controls=[
            ft.Text("Новая карточка", size=22, weight=ft.FontWeight.BOLD, color=T_DARK),
            ft.Text("Выберите категорию:", size=13, color=T_MUTED),
            cat_selector_row,
            tf_term,
            tf_def,
            btn("Сохранить карточку", ft.Icons.SAVE_ROUNDED, add_card, height=52),
        ],
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        spacing=14,
    )

    # ════════════════════════════════════════════════════════════════════════
    #  НАВИГАЦИЯ
    # ════════════════════════════════════════════════════════════════════════
    SCREENS = [
        ("Учить",      ft.Icons.SCHOOL_ROUNDED,     study_screen),
        ("Статистика", ft.Icons.BAR_CHART_ROUNDED,  stats_screen),
        ("Карточки",   ft.Icons.STYLE_ROUNDED,       list_screen),
        ("Добавить",   ft.Icons.ADD_CIRCLE_ROUNDED,  add_screen),
    ]
    nav_btns: list[ft.Container] = []

    def switch(idx: int):
        active_tab[0] = idx
        for i, (_, _, s) in enumerate(SCREENS):
            s.visible = (i == idx)
        for i, nb in enumerate(nav_btns):
            nb.bgcolor = PRIMARY if i == idx else SURFACE
            col: ft.Column = nb.content  # type: ignore
            col.controls[0].color = SURFACE if i == idx else T_MUTED
            col.controls[1].color = SURFACE if i == idx else T_MUTED
        if idx == 1: build_stats()
        if idx == 2: build_cards_list()
        page.update()

    def make_sw(i):
        def h(e): switch(i)
        return h

    for i, (label, icon, _) in enumerate(SCREENS):
        active = i == 0
        nb = ft.Container(
            content=ft.Column(
                controls=[
                    ft.Icon(icon, color=SURFACE if active else T_MUTED, size=20),
                    ft.Text(label, size=10,
                            color=SURFACE if active else T_MUTED,
                            weight=ft.FontWeight.W_600),
                ],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=2,
            ),
            expand=True, height=58,
            bgcolor=PRIMARY if active else SURFACE,
            border_radius=14,
            alignment=ft.Alignment(0, 0),
            on_click=make_sw(i),
            animate=ft.Animation(200, ft.AnimationCurve.EASE_OUT),
        )
        nav_btns.append(nb)

    nav_bar = ft.Container(
        content=ft.Row(controls=nav_btns, spacing=6),
        bgcolor=SURFACE, border_radius=22,
        padding=ft.Padding(left=6, top=6, right=6, bottom=6),
        shadow=ft.BoxShadow(blur_radius=20, color=SHADOW, offset=ft.Offset(0, 4)),
    )

    header = ft.Container(
        content=ft.Row(
            controls=[
                ft.Icon(ft.Icons.BOLT_ROUNDED, color=ACCENT, size=26),
                ft.Text("FlashCards", size=22, weight=ft.FontWeight.BOLD, color=SURFACE),
            ],
            alignment=ft.MainAxisAlignment.CENTER, spacing=8,
        ),
        width=9999, height=64, bgcolor=PRIMARY,
        alignment=ft.Alignment(0, 0),
    )

    content_area = ft.Container(
        content=ft.Column(
            controls=[s for (_, _, s) in SCREENS],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        expand=True,
        padding=ft.Padding(left=16, top=14, right=16, bottom=0),
    )

    page.add(
        ft.Column(
            controls=[
                header,
                content_area,
                ft.Container(
                    content=nav_bar,
                    padding=ft.Padding(left=12, top=8, right=12, bottom=16),
                ),
            ],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=0, expand=True,
        )
    )

    next_card()
    update_progress()


if __name__ == "__main__":
    ft.app(main)
