"""Panel de Pistas (Tab) y alertas superiores, navegables con el motor común de hojas.

Plan y decisiones del jugador: docs/plan-pistas.md. Sonda 0.3.1.

El panel es la raíz nativa notifications_suggestions (hud.gui), cuyo contexto
ActionItemHandler es un tipo: solo existe en esa raíz. Ahí van el observador,
los atajos y los productores de las pistas. Las alertas viven en ingame_topbar
(InGameTopbar.GetAlertItems), la raíz del resumen Alt+Z; sus productores leen
el cursor global. La apertura (IsListVisible) se copia a aac_sg_open para que
el HUD tome y devuelva el foco «suggestions».

Pistas: lista con grupos combinados que se despliegan. Las pistas descartadas
siguen en el modelo con IsVisible falso, así que Arriba/Abajo dejan una marca
(«/f» hacia delante, «/b» hacia atrás) que resuelve en el siguiente pulso el
widget del elemento, saltando los ocultos. aac_sg_from guarda la fila de origen
para quedarse en el borde; vacía, el borde vuelve atrás (tras descartar) o
acaba en la lista vacía. Solo el grupo aac_sg_g muestra sus hijos, así cada
hijo conoce a su grupo; aac_sg_gnext es el elemento que sigue al grupo.

Decisiones del jugador: las pistas solo se marcan leídas con Alt+R (nativo);
Supr descarta, Mayús+Supr restablece; los tooltips dicen Intro/Supr en lugar
de clic (compañera); alertas como segunda categoría; «Nueva pista» y «Nueva
alerta» en Campaña. 0.7.10: las ofertas diplomáticas de la barra superior son la
tercera categoría (Diplomacia), sin Supr, con «Nuevo aviso diplomático» en Campaña.
"""
from __future__ import annotations

from pathlib import Path

import campaign_sheets
import reactive_advice
from campaign_sheets import NATIVE_BLOCKER, PANEL_RAW
from gui_expr import ONE, ZERO, has_items, minus, more, plus, q, size
from gui_source import apply_edits, parse
from sheet_engine import (ACTIVE, ALT_ONLY, INDEX, PLAIN, ROLLOVER, SHIFT_ONLY, Category, Custom, Sheet, any_of,
                          resolver, sheet_options, tick)
from shortcut_diagnostics import get, join, set_value

SPEC = campaign_sheets.spec('suggestions')
PROTOCOL = SPEC.protocol
OUTBOX = SPEC.outbox
NOTIFY = dict(SPEC.extra_outboxes)['notify']
NOTICES = ('', 'open', 'category', 'dismiss', 'reset', 'readall', 'activate', 'native', 'newtip', 'newalert', 'newdiplo')
TOP = 'ActionItemHandler.GetGuiActionItems'
CHILDREN = 'GuiActionItem.GetImportantActionItems'
ALERTS = 'InGameTopbar.GetAlertItems'
UNREAD = 'ActionItemHandler.GetNumberOfUnreadActions'
CAMPAIGN = "GetVariableSystem.HasValue('aac_campaign_focus', 'campaign')"
FOCUS = "GetVariableSystem.HasValue('aac_campaign_focus', 'suggestions')"
# Hojas bajo el panel (F1, F2…): sus flancos deciden si el panel queda encima.
UNDER = tuple(s for s in campaign_sheets.SHEETS if s is not SPEC and s.layer != 'pause')


def first_row() -> str:
    return f'GreaterThan_int32({INDEX}, {ZERO})'


def marks(dangerous: str, read: str) -> str:
    """Solo dos marcas cortas (poca verbosidad): peligro (fondo rojo nativo) y nueva."""
    return join([f"Select_CString({dangerous}, '. Peligro', '')", f"Select_CString({read}, '', '. Nueva')"])


TOGGLED = "GetVariableSystem.HasValue('aac_sg_toggled', 'yes')"
SIMPLE_TEXT = join(['ImportantActionItem.GetLabel', marks(
    'And(Not(ImportantActionItem.IsUnimportant), ImportantActionItem.GetActionType.IsDangerous)', 'ImportantActionItem.IsRead')])
CHILD_TEXT = join(['ImportantActionItem.GetCombinedLabel', marks(
    'And(Not(ImportantActionItem.IsUnimportant), ImportantActionItem.GetActionType.IsDangerous)', 'ImportantActionItem.IsRead')])
# IMPORTANT_ACTION_COMBINED_LABEL más el número nativo (text_single GetNumberOfVisibleItems).
# Al desplegar o plegar con Intro solo se anuncia el nuevo estado, como en F2.
GROUP_TEXT = (f"Select_CString({TOGGLED}, Select_CString(GuiActionItem.IsExpanded, 'Desplegado', 'Plegado'), "
              + join(['GuiActionItem.GetCombinedGroupLabel', "', '", 'IntToString(GuiActionItem.GetNumberOfVisibleItems)',
                      "Select_CString(GuiActionItem.IsExpanded, ', desplegado', ', plegado')",
                      marks('And(Not(GuiActionItem.IsUnimportant), GuiActionItem.HasAnyActionIsDangerous)', 'GuiActionItem.IsRead')])
              + ')')
# 0.6.9: los consejos reactivos (alertas «?») no tienen «_label» y GetLabel devolvía la clave; ver reactive_advice.py.
ALERT_TEXT = join([reactive_advice.readable('GUIAlertItem.GetImportantAction.GetLabel'),
                   "Select_CString(GUIAlertItem.GetImportantActionType.IsDangerous, '. Peligro', '')"])
TIPS_LABEL = join(["Localize('CURRENT_SITUATION_TIPS')",
                   f"Select_CString(GreaterThan_int32({UNREAD}, {ZERO}), Concatenate(', ', Concatenate(IntToString({UNREAD}), ' sin leer')), '')"])
ALERT_COUNT = 'aac_sg_alert_count'
ALERTS_ANY = "GetVariableSystem.HasValue('aac_sg_alerts_any', 'yes')"
ALERTS_LABEL = f"Concatenate('Alertas', Select_CString({ALERTS_ANY}, Concatenate(', ', {get(ALERT_COUNT)}), ''))"
# 0.7.10: ofertas diplomáticas de la barra superior (InGameTopbar.GetDiplomaticItems): respuesta pendiente a una
# interacción, compromiso que ya puede casarse, fin de guerra y resultado de batalla. Suenan al añadirse
# (sfx_ui_notifications_topbar_diplomacy) y no son mensajes: no salen en el Registro de mensajes.
DIPLOMACY = 'InGameTopbar.GetDiplomaticItems'
DIPLO_COUNT = 'aac_sg_diplo_count'
DIPLO_ANY = "GetVariableSystem.HasValue('aac_sg_diplo_any', 'yes')"
DIPLO_LABEL = f"Concatenate('Diplomacia', Select_CString({DIPLO_ANY}, Concatenate(', ', {get(DIPLO_COUNT)}), ''))"
DAYS = 'DiplomaticItem.GetDaysUntilTimeout'
# El juego muestra la cuenta atrás por debajo de 30 días; el detalle (Mayús+V) da la fecha y lo que pasará.
DIPLO_TEXT = join(['DiplomaticItem.GetTooltip', (
    f"Select_CString(And(LessThan_int32({DAYS}, '(int32)30'), GreaterThan_int32({DAYS}, '(int32)0')), "
    f"Select_CString(EqualTo_int32({DAYS}, '(int32)1'), '. Queda 1 día', "
    f"Concatenate('. Quedan ', Concatenate(IntToString({DAYS}), ' días'))), '')")])
DIPLO_DETAIL = join(['DiplomaticItem.GetTooltip', "'. '", 'DiplomaticItem.GetTimeoutDesc'])


def nav(focused: str) -> str:
    return f'And({focused}, {PLAIN})'


HOLD = "'wwww'"
WARM = 'w' * 8    # pulsos de 0,5 s de los avisos de Campaña tras cargar


def dismissal(s: Sheet, marker: str, kind: str) -> list[tuple[str, str]]:
    """Tras descartar se lee el siguiente visible; sin él, el anterior; sin ninguno, la lista vacía.

    Run 143a6d8b: el pulso siguiente aún veía visible la pista descartada y se
    anunció «Descartada» con ella antes de pasar a la siguiente. La marca espera
    ahora cuatro pulsos («<kind>/wait», aac_sg_hold) antes de buscar desde ella.
    aac_sg_dismissed: si con ella se vacían las no leídas, no es Alt+R.
    """
    return [(s.v('from'), "''"), (s.v('pending'), marker), (s.v('hold'), HOLD), (s.v('cursor'), q(kind + '/wait')),
            (s.v('notice'), "'dismiss'"), (s.v('detail'), "''"), (s.v('sig'), "''"), (s.v('toggled'), "''"),
            (s.v('dismissed'), "'yes'"), (s.v('watch'), "'yes'"), (s.v('stuck'), "''")]


def dismiss_button(s: Sheet, name: str, focused: str, action: str, marker: str, kind: str) -> str:
    return s.button(name, '_delete', nav(focused), dismissal(s, marker, kind), extra=f'onclick = "[{action}]"')


def waiter(s: Sheet, kind: str) -> str:
    """Resuelve «<kind>/wait» tras los pulsos de aac_sg_hold con la marca guardada en aac_sg_pending."""
    hold = s.g('hold')
    shorter = f"Select_CString(EqualTo_string({hold}, 'wwww'), 'www', Select_CString(EqualTo_string({hold}, 'www'), 'ww', " \
              f"Select_CString(EqualTo_string({hold}, 'ww'), 'w', '')))"
    done = f"Or(EqualTo_string({hold}, 'w'), EqualTo_string({hold}, ''))"
    return resolver(s, f'{s.p}{kind}_wait', q(kind + '/wait'), [
        (s.v('cursor'), f"Select_CString({done}, {s.g('pending')}, {q(kind + '/wait')})"), (s.v('hold'), shorter)])


def activation(s: Sheet) -> str:
    """Intro ejecuta la acción nativa; «Activada» confirma la pulsación (la ventana que abra puede no ser accesible)."""
    return set_value(s.v('notice'), "'activate'", 'onclick') + '\n' + set_value(s.v('sig'), "''", 'onclick')


class TipList(Custom):
    key = 'tip_list'

    def present(self, sheet: Sheet) -> str:
        return 'ActionItemHandler.HasAvailableCurrentSituationItems'

    def first_entry(self, sheet: Sheet) -> str:
        return "'tip/first'"

    def last_entry(self, sheet: Sheet) -> str:
        return "'tip/last'"

    def widgets(self, s: Sheet, session: str) -> str:
        cursor, origin, quiet = s.v('cursor'), s.v('from'), s.quiet()
        no_origin = f"EqualTo_string({get(origin)}, '')"

        def path(*parts: str) -> str:
            return join(["'tip/'", *parts])

        # --- elemento de primer nivel (contexto GuiActionItem; INDEX es el elemento) ---
        i = f'IntToString({INDEX})'
        here = path(i)
        visible = 'GuiActionItem.IsVisible'
        unfolded = f'And(GuiActionItem.HasMultipleActions, And(GuiActionItem.IsExpanded, {has_items(CHILDREN)}))'
        following = path(plus(), q('/f'))
        previous = path(minus(), q('/b'))
        enter = [(s.v('g'), i), (s.v('gnext'), f"Select_CString({more(TOP)}, {following}, '')")]
        focused = f'And({s.live}, {s.cursor_is(here)})'
        last_child = join([here, q('/'), minus(size(CHILDREN)), q('/b')])
        top_moves = (
            s.button(f'{s.p}tip_up', '_up', nav(focused),
                     [(origin, here), (cursor, f'Select_CString({first_row()}, {previous}, {here})'), *quiet]) +
            s.button(f'{s.p}tip_down', '_down', nav(focused),
                     [(origin, here), *enter, (cursor, f"Select_CString({unfolded}, {path(i, q('/0/f'))}, "
                                                       f"Select_CString({more(TOP)}, {following}, {here}))"), *quiet]) +
            resolver(s, f'{s.p}tip_forward', path(i, q('/f')), [
                (cursor, f"Select_CString({visible}, {here}, Select_CString({more(TOP)}, {following}, "
                         f"Select_CString({no_origin}, {path(i, q('/b'))}, {get(origin)})))")]) +
            resolver(s, f'{s.p}tip_back', path(i, q('/b')), [
                *enter,
                (cursor, f"Select_CString({visible}, Select_CString({unfolded}, {last_child}, {here}), "
                         f"Select_CString({first_row()}, {previous}, Select_CString({no_origin}, 'empty:tips', {get(origin)})))")]))
        # Pista simple: la acción nativa es la de su primera acción visible (button_current_situation_item).
        simple = f'''widget = {{ name = {s.p}tip_simple size = {{ 1 1 }} alwaystransparent = yes
            visible = "[Not(GuiActionItem.HasMultipleActions)]"
            datacontext = "[GuiActionItem.GetFirstVisibleActionItem]"
            {s.action_button(f'{s.p}tip_open', focused, 'ImportantActionItem.OnClick', activation(s))}
            {dismiss_button(s, f'{s.p}tip_dismiss', focused, 'ImportantActionItem.Dismiss', path(i, q('/f')), 'tip')}
            {s.publisher(session, f'{s.p}tip_publish', focused, 'scalar', SIMPLE_TEXT, 'ImportantActionItem.GetTooltip')}
        }}'''
        # Grupo combinado: Intro despliega o pliega (GuiActionItem.OnClick, botón nativo multiple).
        group = f'''widget = {{ name = {s.p}tip_group size = {{ 1 1 }} alwaystransparent = yes
            visible = "[GuiActionItem.HasMultipleActions]"
            {s.action_button(f'{s.p}tip_toggle', focused, 'GuiActionItem.OnClick',
                             set_value(s.v('sig'), "''", 'onclick') + chr(10) + set_value(s.v('toggled'), "'yes'", 'onclick'))}
            {dismiss_button(s, f'{s.p}tip_group_dismiss', focused, 'GuiActionItem.Dismiss', path(i, q('/f')), 'tip')}
            {s.publisher(session, f'{s.p}tip_group_publish', focused, 'scalar', GROUP_TEXT, 'GuiActionItem.GetCombinedTooltip')}
        }}'''

        # --- acción de un grupo desplegado (contexto ImportantActionItem; aac_sg_g es su grupo) ---
        base = path(s.g('g'))
        child = join([base, q('/'), f'IntToString({INDEX})'])
        child_visible = 'ImportantActionItem.IsVisible'
        child_next = join([base, q('/'), plus(), q('/f')])
        child_previous = join([base, q('/'), minus(), q('/b')])
        gnext = f"Select_CString(Not(EqualTo_string({s.g('gnext')}, '')), {s.g('gnext')}, {{}})"
        cfocused = f'And({s.live}, {s.cursor_is(child)})'
        child_widgets = (
            s.button(f'{s.p}tip_child_up', '_up', nav(cfocused),
                     [(origin, child), (cursor, f'Select_CString({first_row()}, {child_previous}, {base})'), *quiet]) +
            s.button(f'{s.p}tip_child_down', '_down', nav(cfocused),
                     [(origin, child), (cursor, f"Select_CString({more(CHILDREN)}, {child_next}, {gnext.format(child)})"), *quiet]) +
            resolver(s, f'{s.p}tip_child_forward', join([child, q('/f')]), [
                (cursor, f"Select_CString({child_visible}, {child}, Select_CString({more(CHILDREN)}, {child_next}, "
                         + gnext.format(f"Select_CString({no_origin}, {join([base, q('/b')])}, {get(origin)})") + '))')]) +
            resolver(s, f'{s.p}tip_child_back', join([child, q('/b')]), [
                (cursor, f'Select_CString({child_visible}, {child}, Select_CString({first_row()}, {child_previous}, {base}))')]) +
            s.action_button(f'{s.p}tip_child_open', cfocused, 'ImportantActionItem.OnClick', activation(s)) +
            dismiss_button(s, f'{s.p}tip_child_dismiss', cfocused, 'ImportantActionItem.Dismiss', join([child, q('/f')]), 'tip') +
            s.publisher(session, f'{s.p}tip_child_publish', cfocused, 'scalar', CHILD_TEXT, 'ImportantActionItem.GetTooltip'))

        category = s.category_of(self.key)
        roots = (
            waiter(s, 'tip') +
            resolver(s, f'{s.p}tip_first', "'tip/first'", [
                (origin, "''"), (cursor, f"Select_CString({has_items(TOP)}, 'tip/0/f', 'empty:tips')")]) +
            resolver(s, f'{s.p}tip_last', "'tip/last'", [
                (origin, "''"), (cursor, f"Select_CString({has_items(TOP)}, {path(minus(size(TOP)), q('/b'))}, 'empty:tips')")]))
        # La poda va en widgets propios: así INDEX es el del elemento padre (como en F2).
        return roots + f'''widget = {{ name = {s.p}tips size = {{ 1 1 }} alwaystransparent = yes
        visible = "[And({s.live}, {s.cat_is(category)})]"
        datamodel = "[{TOP}]"
        item = {{ widget = {{ name = {s.p}tip size = {{ 1 1 }} alwaystransparent = yes
            {top_moves}
            {simple}
            {group}
            widget = {{ name = {s.p}tip_unfolded size = {{ 1 1 }} alwaystransparent = yes
                visible = "[And({unfolded}, EqualTo_string({s.g('g')}, {i}))]"
                widget = {{ name = {s.p}tip_children size = {{ 1 1 }} alwaystransparent = yes
                    datamodel = "[{CHILDREN}]"
                    item = {{ widget = {{ name = {s.p}tip_child size = {{ 1 1 }} alwaystransparent = yes
                        widget = {{ size = {{ 1 1 }} alwaystransparent = yes
                            datacontext = "[GuiActionImportantActionItem.GetImportantAction]"
                            {child_widgets}
                        }}
                    }} }}
                }}
            }}
        }} }}
    }}'''


class AlertList(Custom):
    """Alertas superiores: sus widgets van en ingame_topbar (alert_widgets), no en el panel."""
    key = 'alert_list'

    def present(self, sheet: Sheet) -> str:
        return ALERTS_ANY

    def first_entry(self, sheet: Sheet) -> str:
        return "'alert/first'"

    def last_entry(self, sheet: Sheet) -> str:
        return "'alert/last'"

    def widgets(self, s: Sheet, session: str) -> str:
        return ''


class DiplomacyList(Custom):
    """Ofertas diplomáticas de la barra superior: sus widgets van en ingame_topbar (diplomacy_widgets)."""
    key = 'diplo_list'

    def present(self, sheet: Sheet) -> str:
        return DIPLO_ANY

    def first_entry(self, sheet: Sheet) -> str:
        return "'diplo/first'"

    def last_entry(self, sheet: Sheet) -> str:
        return "'diplo/last'"

    def widgets(self, s: Sheet, session: str) -> str:
        return ''


TIPS = Category('tips', TIPS_LABEL, (TipList(),), empty="Localize('CURRENT_SITUATION_SUGGESTIONS_EMPTY')")
ALERTS_CATEGORY = Category('alerts', ALERTS_LABEL, (AlertList(),), empty="'Ninguna alerta'")
DIPLOMACY_CATEGORY = Category('diplomacy', DIPLO_LABEL, (DiplomacyList(),), empty="'Ningún aviso diplomático'")
CATEGORIES = (TIPS, ALERTS_CATEGORY, DIPLOMACY_CATEGORY)


def by_category(alerts: str, diplomacy: str, tips: str) -> str:
    """Marca según la categoría actual del panel (alertas, diplomacia o pistas)."""
    return (f"Select_CString({SHEET.cat_is(ALERTS_CATEGORY)}, {alerts}, "
            f"Select_CString({SHEET.cat_is(DIPLOMACY_CATEGORY)}, {diplomacy}, {tips}))")


class SuggestionsSheet(Sheet):
    def quiet(self) -> list[tuple[str, str]]:
        # Cualquier movimiento o repetición vuelve a leer el grupo completo.
        return super().quiet() + [(self.v('toggled'), "''")]

    def move(self, category: str, target: str | None = None, *, notice: str = "''") -> list[tuple[str, str]]:
        # Sin origen, el borde de una lista recién abierta acaba en la lista vacía.
        return super().move(category, target, notice=notice) + [(self.v('from'), "''"), (self.v('toggled'), "''")]

    def claim_changes(self) -> list[tuple[str, str]]:
        """La identidad cambia con cada apertura del panel (aac_sg_session, order_widget).

        Run 2b0c6604: al volver de F1 o de una ventana nativa el panel empezaba de nuevo
        («Pistas, 6 sin leer» y la primera). Ahora solo una apertura nueva reinicia; al
        volver se relee la pista actual (sig vacía) y el vigilante cubre una que ya no esté.
        La primera entrada de Pistas no depende del ciclo de 0,2 s (aún sin calcular al abrir).
        """
        kept = [(name, value) for name, value in super().claim_changes()
                if name not in (self.v('char'), self.v('cursor'))]
        return kept + [(self.first_var('tips'), "'tip/first'"), (self.v('unread'), "''"), (self.v('from'), "''"),
                       (self.v('notice'), "''"), (self.v('detail'), "''"), (self.v('watch'), "'yes'"),
                       (self.v('stuck'), "''")]

    # El aviso de ventana nativa va entre los widgets del panel (panel_widgets).
    NATIVE_IN_WINDOW = False

    def release_changes(self) -> list[tuple[str, str]]:
        # Con una ventana nativa encima el foco pasa a «native» (motor, yields); la
        # identidad es la apertura (aac_sg_session) y no se borra al ceder.
        return [(name, value) for name, value in super().release_changes() if name != self.v('char')]

    def extra_keys(self) -> str:
        # Mayús+Supr: botón nativo «Restablecer» (reset_dismissed), sin atajo propio en el juego.
        first = by_category("'alert/first'", "'diplo/first'", "'tip/first'")
        return self.button(f'{self.p}reset', '_shift_delete', f'And({self.live}, {SHIFT_ONLY})',
                           [(self.v('notice'), "'reset'"), (self.v('from'), "''"), (self.v('cursor'), first),
                            (self.v('detail'), "''"), (self.v('sig'), "''"), (self.v('toggled'), "''"),
                            (self.v('dismissed'), "'yes'")],
                           extra='onclick = "[ActionItemHandler.ResetAllDismissed]"') + \
            self.button(f'{self.p}read_all', 'mark_actions_read', f'And({self.live}, {ALT_ONLY})',
                        # Run 143a6d8b: Alt+R abría la Fe (hud_faith) y no marcaba nada. Con el foco del
                        # panel se cede hud_faith (adapt_hud) y este receptor llama al botón nativo.
                        [(self.v('notice'), "'readall'"), (self.v('detail'), "''"), (self.v('sig'), "''"),
                         (self.v('unread'), "'0'")],
                        extra='onclick = "[ActionItemHandler.MarkAllItemsAsRead]"')

    def hud_widgets(self, session: str = '') -> str:
        return order_widget() + '\n' + constants_widget() + '\n' + native_widget() + '\n' + super().hud_widgets(session)


SHEET = SuggestionsSheet(
    **sheet_options(SPEC), root='ActionItemHandler', root_widget='aac_suggestions',
    identity="GetVariableSystem.Get('aac_sg_session')",
    categories=CATEGORIES, tabs=(), fixed_count=len(CATEGORIES), notices=NOTICES)
VARIABLES = SHEET.variables() + tuple(SHEET.v(n) for n in (
    'g', 'gnext', 'from', 'toggled', 'unread', 'readall', 'dismissed', 'pending', 'hold', 'stuck', 'watch', 'native',
    'native_go', 'native_back', 'native_free', 'session', 'top', 'top_prev', 'was', *(s.tag + '_was' for s in UNDER),
    *(s.tag + '_over' for s in UNDER),
    'tips_base', 'tips_calm', 'tips_go', 'tips_warm', 'alerts_base', 'alerts_calm', 'alerts_go', 'alerts_warm',
    'alerts_any', 'alert_count', 'diplo_base', 'diplo_calm', 'diplo_go', 'diplo_warm', 'diplo_any',
    'diplo_count')) + ('aac_sg_open', NOTIFY)


def order_widget() -> str:
    """aac_sg_top: el panel es lo último abierto (flanco de subida) frente a las hojas.

    Si una hoja que tapó al panel se cierra con el panel abierto, el panel vuelve a quedar encima
    (F1 abierta desde una pista con F2 debajo: al cerrarla, el panel y no F2).
    Hay un flanco por hoja registrada bajo el panel (aac_sg_<hoja>_was).

    0.7.2 (run 18e48e80): creencias personales, abierta desde una alerta, abrió la confirmación del juego encima; al
    aceptarla, el panel volvió encima y se quedó el foco nueve segundos, aunque las creencias seguían abiertas. Solo
    restaura el panel el cierre de una hoja que se abrió con el panel encima (aac_sg_<hoja>_over).
    """
    was = SHEET.has('was', 'yes')
    risen = f'And({PANEL_RAW}, Not({was}))'

    def rose(s) -> str:
        return f"And({s.raw}, Not({SHEET.has(s.tag + '_was', 'yes')}))"
    sheet_risen = any_of([rose(s) for s in UNDER])
    sheet_fallen = any_of([f"And(Not({s.raw}), And({SHEET.has(s.tag + '_was', 'yes')}, {SHEET.has(s.tag + '_over', 'yes')}))"
                           for s in UNDER])
    top = (f"Select_CString(Not({PANEL_RAW}), '', Select_CString({risen}, 'yes', "
           f"Select_CString({sheet_risen}, '', Select_CString({sheet_fallen}, 'yes', {SHEET.g('top')}))))")
    above = SHEET.has('top_prev', 'yes')
    statements = '\n'.join((
        set_value(SHEET.v('top_prev'), SHEET.g('top')),
        set_value(SHEET.v('top'), top),
        # Se abrió con el panel encima: al cerrarse, el panel vuelve encima. Cerrada, se olvida.
        *(set_value(SHEET.v(s.tag + '_over'), f"Select_CString({rose(s)}, Select_CString({above}, 'yes', ''), "
                                              f"Select_CString({s.raw}, {SHEET.g(s.tag + '_over')}, ''))") for s in UNDER),
        set_value(SHEET.v('was'), f"Select_CString({PANEL_RAW}, 'yes', '')"),
        *(set_value(SHEET.v(s.tag + '_was'), f"Select_CString({s.raw}, 'yes', '')") for s in UNDER)))
    return f'''widget = {{ name = aac_sg_order size = {{ 1 1 }} alwaystransparent = yes
        visible = "[{ACTIVE}]"
        {tick('aac_sg_order', statements)}
    }}'''


def native_widget() -> str:
    """Del foco «native» a Campaña cuando la ventana nativa se cierra y nada la sustituye.

    Si el panel sigue abierto lo toma él (su fuente incluye «native»); si no, tras dos
    pulsos sin ventana nativa ni hoja abierta, Campaña (y se anuncia).
    """
    native = "GetVariableSystem.HasValue('aac_campaign_focus', 'native')"
    free = f'And({native}, Not(Or({NATIVE_BLOCKER}, {campaign_sheets.any_opened()})))'
    go = f"And({free}, {SHEET.has('native_free', 'yes')})"
    changes = [('aac_generation', f"Concatenate({get('aac_generation')}, 'g')"), ('aac_revision', "'r'"),
               ('aac_campaign_focus', "'campaign'"), ('aac_window', "'campaign'"), ('aac_stack', "'campaign'"),
               ('aac_event_cursor', "'campaign'"), ('aac_event_sig', "''")]
    statements = '\n'.join((
        set_value(SHEET.v('native_back'), f"Select_CString({go}, 'yes', '')"),
        SHEET.guarded(changes, SHEET.v('native_back')),
        set_value(SHEET.v('native_free'), f"Select_CString({free}, 'yes', '')")))
    return f'''widget = {{ name = aac_sg_native_return size = {{ 1 1 }} alwaystransparent = yes
        visible = "[And({ACTIVE}, Not(IsPauseMenuShown))]"
        {tick('aac_sg_native_return', statements, '0.15')}
    }}'''


def constants_widget() -> str:
    """Centinela de revisión para los avisos de Campaña, una sola vez.

    0.5.15: el relleno lo añade el emisor; aac_sg_nready solo marca las constantes listas.
    """
    pad, rollover = 'aac_sg_nready', 'aac_sg_nrollover'
    statements = set_value(pad, "'yes'") + '\n' + set_value(rollover, ROLLOVER)
    return f'''widget = {{ name = aac_sg_constants size = {{ 1 1 }} alwaystransparent = yes
        visible = "[And({ACTIVE}, Not(GetVariableSystem.Exists('{pad}')))]"
        {tick('aac_sg_constants', statements)}
    }}'''


def notifier(session: str, name: str, count: str, notice: str, category: str, text: str) -> str:
    """«Nueva pista» / «Nueva alerta» al subir el contador nativo, solo con foco Campaña estable.

    La GUI no convierte texto en número: la subida se reconoce comparando la base
    guardada con el contador menos 1…9. Fuera de Campaña el aviso espera (salvo con
    el panel abierto, donde la lista ya la muestra); el buzón ocupado también.
    Run 143a6d8b: al cargar la partida los contadores suben de cero y se oían
    «Nueva alerta» y «Nueva pista»; los primeros 4 s solo fijan la base.
    """
    base, calm, go, warm = (SHEET.v(f'{name}_{n}') for n in ('base', 'calm', 'go', 'warm'))
    warmed = f"GetVariableSystem.HasValue('{warm}', '{WARM}')"
    up = any_of([f"EqualTo_string({get(base)}, IntToString(Subtract_int32({count}, '(int32){k}')))" for k in range(1, 10)])
    publish = f"GetVariableSystem.HasValue('{go}', 'yes')"
    rollover = f"EqualTo_string({get('aac_revision')}, {get('aac_sg_nrollover')})"
    wire = join([f"'help help {PROTOCOL}|{session}|'", get('aac_generation'), "'|'", get('aac_revision'),
                 f"'|{notice}|0|{category}|scalar|-1|0|AAC_CATEGORY||AAC_TAB||AAC_TEXT|'",
                 # 0.9.4: el texto va en su propio literal para que el paso final lo traduzca (gui_text.localize_output).
                 f"'{text}'", "'|AAC_END|'"])
    statements = '\n'.join((
        set_value(go, f"Select_CString(And({warmed}, And({up}, And({CAMPAIGN}, And(GetVariableSystem.HasValue('{calm}', 'yes'), "
                      f"EqualTo_string({get(NOTIFY)}, ''))))), 'yes', '')"),
        set_value('aac_generation', f"Select_CString(And({publish}, {rollover}), Concatenate({get('aac_generation')}, 'g'), {get('aac_generation')})"),
        set_value('aac_revision', f"Select_CString({publish}, Select_CString({rollover}, 'r', Concatenate({get('aac_revision')}, 'r')), {get('aac_revision')})"),
        set_value(NOTIFY, f'Select_CString({publish}, {wire}, {get(NOTIFY)})'),
        set_value(base, f'Select_CString(Or(Not({warmed}), Or(Not({up}), Or({publish}, {FOCUS}))), IntToString({count}), {get(base)})'),
        set_value(calm, f"Select_CString({CAMPAIGN}, 'yes', '')"),
        set_value(warm, f"Select_CString({warmed}, {get(warm)}, Concatenate({get(warm)}, 'w'))")))
    return f'''widget = {{ name = aac_sg_{name}_notifier size = {{ 1 1 }} alwaystransparent = yes
        visible = "[And({ACTIVE}, And(Not(IsPauseMenuShown), GetVariableSystem.Exists('aac_sg_nready')))]"
        {tick(f'aac_sg_{name}_notifier', statements, '0.5')}
    }}'''


def bridge_statements() -> str:
    """aac_sg_open para el HUD y, en el mismo paso, aac_sg_session alternada en cada apertura.

    La identidad de la hoja es aac_sg_session: una apertura nueva empieza por la primera
    pista; volver de F1 o de una ventana nativa conserva el cursor. Ir juntos evita que el
    HUD tome el foco con la sesión anterior.
    """
    risen = f"And(ActionItemHandler.IsListVisible, Not({PANEL_RAW}))"
    session = f"Select_CString({risen}, Select_CString({SHEET.has('session', 'a')}, 'b', 'a'), {SHEET.g('session')})"
    return set_value(SHEET.v('session'), session) + '\n' + \
        set_value('aac_sg_open', "Select_CString(ActionItemHandler.IsListVisible, 'yes', '')")


def panel_widgets(session: str) -> str:
    """Hijos de la raíz notifications_suggestions."""
    bridge = f'''widget = {{ name = aac_sg_bridge size = {{ 1 1 }} alwaystransparent = yes
        visible = "[{ACTIVE}]"
        {tick('aac_sg_bridge', bridge_statements())}
    }}'''
    # Alt+R es nativo (mark_actions_read): se anuncia al ver las no leídas en cero.
    prev = SHEET.v('unread')
    fire = (f"And(Not(EqualTo_string({get(prev)}, '')), And(Not(EqualTo_string({get(prev)}, '0')), "
            f"And(EqualTo_int32({UNREAD}, {ZERO}), Not({SHEET.has('dismissed', 'yes')}))))")
    statements = '\n'.join((
        set_value(SHEET.v('readall'), f"Select_CString({fire}, 'yes', '')"),
        SHEET.guarded([(SHEET.v('notice'), "'readall'"), (SHEET.v('detail'), "''"), (SHEET.v('sig'), "''")], SHEET.v('readall')),
        set_value(prev, f'IntToString({UNREAD})'),
        set_value(SHEET.v('dismissed'), "''")))
    readall = f'''widget = {{ name = aac_sg_readall size = {{ 1 1 }} alwaystransparent = yes
        visible = "[{SHEET.live}]"
        {tick('aac_sg_readall', statements, '0.1')}
    }}'''
    # Vigilante: si en ~1 s ningún productor publica el cursor (marca sin widget, p. ej. la
    # última pista descartada que sale del modelo), se vuelve al final visible de la categoría.
    signature = join([get('aac_generation'), "'/'", SHEET.g('cursor'), "'/'", SHEET.g('detail')])
    stuck = f"Not(EqualTo_string({SHEET.g('sig')}, {signature}))"
    rescue = f"GetVariableSystem.HasValue('{SHEET.v('stuck')}', 'wwww')"
    statements = '\n'.join((
        set_value(SHEET.v('from'), f"Select_CString({rescue}, '', {SHEET.g('from')})"),
        set_value(SHEET.v('cursor'), f"Select_CString({rescue}, {by_category(q('alert/last'), q('diplo/last'), q('tip/last'))}, {SHEET.g('cursor')})"),
        set_value(SHEET.v('watch'), f"Select_CString(Or({rescue}, Not({stuck})), '', {SHEET.g('watch')})"),
        set_value(SHEET.v('stuck'), f"Select_CString(Or({rescue}, Not({stuck})), '', Concatenate({SHEET.g('stuck')}, 'w'))")))
    # Run 2b0c6604: siempre activo, rescató sin motivo al volver de F1. Solo vigila tras Supr o al volver.
    watchdog = f'''widget = {{ name = aac_sg_watchdog size = {{ 1 1 }} alwaystransparent = yes
        visible = "[And({SHEET.live}, {SHEET.has('watch', 'yes')})]"
        {tick('aac_sg_watchdog', statements, '0.25')}
    }}'''
    # Una ventana nativa central o de interacción encima: el HUD devuelve el foco
    # (apertura del panel) y antes se avisa, porque esa ventana aún no se lee.
    native = SHEET.native_widgets()
    return '\n'.join((bridge, readall, watchdog, native, notifier(session, 'tips', UNREAD, 'newtip', 'tips', 'Nueva pista'),
                      SHEET.window_widgets(session)))


def alert_widgets(session: str) -> str:
    """Hijos de ingame_topbar: puente de alertas, aviso «Nueva alerta» y la lista navegable."""
    s = SHEET
    cursor, origin, quiet = s.v('cursor'), s.v('from'), s.quiet()
    no_origin = f"EqualTo_string({get(origin)}, '')"
    bridge = f'''widget = {{ name = aac_sg_alert_bridge size = {{ 1 1 }} alwaystransparent = yes
        visible = "[{ACTIVE}]"
        {tick('aac_sg_alert_bridge', set_value(ALERT_COUNT, f'IntToString({size(ALERTS)})') + chr(10) +
              set_value('aac_sg_alerts_any', f"Select_CString({has_items(ALERTS)}, 'yes', '')"), '0.1')}
    }}'''
    here = join(["'alert/'", f'IntToString({INDEX})'])
    following = join(["'alert/'", plus(), q('/f')])
    previous = join(["'alert/'", minus(), q('/b')])
    # Al descartarla, la alerta anima su salida antes de dejar el modelo (IsRemoving).
    visible = 'Not(GUIAlertItem.IsRemoving)'
    focused = f'And({s.live}, {s.cursor_is(here)})'
    item = (
        s.button(f'{s.p}alert_up', '_up', nav(focused),
                 [(origin, here), (cursor, f'Select_CString({first_row()}, {previous}, {here})'), *quiet]) +
        s.button(f'{s.p}alert_down', '_down', nav(focused),
                 [(origin, here), (cursor, f'Select_CString({more(ALERTS)}, {following}, {here})'), *quiet]) +
        resolver(s, f'{s.p}alert_forward', join([here, q('/f')]), [
            (cursor, f"Select_CString({visible}, {here}, Select_CString({more(ALERTS)}, {following}, "
                     f"Select_CString({no_origin}, {join([here, q('/b')])}, {get(origin)})))")]) +
        resolver(s, f'{s.p}alert_back', join([here, q('/b')]), [
            (cursor, f"Select_CString({visible}, {here}, Select_CString({first_row()}, {previous}, "
                     f"Select_CString({no_origin}, 'empty:alerts', {get(origin)})))")]) +
        s.action_button(f'{s.p}alert_open', focused, 'GUIAlertItem.OnClick',
                        activation(s) + '\n' + set_value(reactive_advice.WANT, "'w'", 'onclick')) +
        dismiss_button(s, f'{s.p}alert_dismiss', focused, 'GUIAlertItem.OnRightClick', join([here, q('/f')]), 'alert') +
        s.publisher(session, f'{s.p}alert_publish', focused, 'scalar', ALERT_TEXT, 'GUIAlertItem.GetTooltip'))
    roots = (
        waiter(s, 'alert') +
        resolver(s, f'{s.p}alert_first', "'alert/first'", [
            (origin, "''"), (cursor, f"Select_CString({has_items(ALERTS)}, 'alert/0/f', 'empty:alerts')")]) +
        resolver(s, f'{s.p}alert_last', "'alert/last'", [
            (origin, "''"), (cursor, f"Select_CString({has_items(ALERTS)}, {join([chr(39) + 'alert/' + chr(39), minus(size(ALERTS)), q('/b')])}, 'empty:alerts')")]))
    return '\n'.join((bridge, notifier(session, 'alerts', size(ALERTS), 'newalert', 'alerts', 'Nueva alerta'), roots,
                      f'''widget = {{ name = {s.p}alerts size = {{ 1 1 }} alwaystransparent = yes
        visible = "[And({s.live}, {s.cat_is(ALERTS_CATEGORY)})]"
        datamodel = "[{ALERTS}]"
        item = {{ widget = {{ name = {s.p}alert size = {{ 1 1 }} alwaystransparent = yes
            {item}
        }} }}
    }}'''))


def diplomacy_widgets(session: str) -> str:
    """Hijos de ingame_topbar: puente, aviso «Nuevo aviso diplomático» y la lista navegable de ofertas.

    Intro llama al clic nativo (abre la propuesta, el resumen de guerra o el resultado de batalla). Supr no
    hace nada: el clic secundario nativo rechaza la propuesta o rompe el compromiso, no solo descarta.
    """
    s = SHEET
    cursor, origin, quiet = s.v('cursor'), s.v('from'), s.quiet()
    no_origin = f"EqualTo_string({get(origin)}, '')"
    bridge = f'''widget = {{ name = aac_sg_diplo_bridge size = {{ 1 1 }} alwaystransparent = yes
        visible = "[{ACTIVE}]"
        {tick('aac_sg_diplo_bridge', set_value(DIPLO_COUNT, f'IntToString({size(DIPLOMACY)})') + chr(10) +
              set_value('aac_sg_diplo_any', f"Select_CString({has_items(DIPLOMACY)}, 'yes', '')"), '0.1')}
    }}'''
    here = join(["'diplo/'", f'IntToString({INDEX})'])
    following = join(["'diplo/'", plus(), q('/f')])
    previous = join(["'diplo/'", minus(), q('/b')])
    # Ocultas o saliendo de la barra (IsRemoving, animación de salida): se saltan como las alertas.
    visible = 'And(DiplomaticItem.IsVisible, Not(DiplomaticItem.IsRemoving))'
    focused = f'And({s.live}, {s.cursor_is(here)})'
    item = (
        s.button(f'{s.p}diplo_up', '_up', nav(focused),
                 [(origin, here), (cursor, f'Select_CString({first_row()}, {previous}, {here})'), *quiet]) +
        s.button(f'{s.p}diplo_down', '_down', nav(focused),
                 [(origin, here), (cursor, f'Select_CString({more(DIPLOMACY)}, {following}, {here})'), *quiet]) +
        resolver(s, f'{s.p}diplo_forward', join([here, q('/f')]), [
            (cursor, f"Select_CString({visible}, {here}, Select_CString({more(DIPLOMACY)}, {following}, "
                     f"Select_CString({no_origin}, {join([here, q('/b')])}, {get(origin)})))")]) +
        resolver(s, f'{s.p}diplo_back', join([here, q('/b')]), [
            (cursor, f"Select_CString({visible}, {here}, Select_CString({first_row()}, {previous}, "
                     f"Select_CString({no_origin}, 'empty:diplomacy', {get(origin)})))")]) +
        s.action_button(f'{s.p}diplo_open', focused, 'DiplomaticItem.OnClick', activation(s)) +
        s.publisher(session, f'{s.p}diplo_publish', focused, 'scalar', DIPLO_TEXT, DIPLO_DETAIL))
    roots = (
        resolver(s, f'{s.p}diplo_first', "'diplo/first'", [
            (origin, "''"), (cursor, f"Select_CString({has_items(DIPLOMACY)}, 'diplo/0/f', 'empty:diplomacy')")]) +
        resolver(s, f'{s.p}diplo_last', "'diplo/last'", [
            (origin, "''"), (cursor, f"Select_CString({has_items(DIPLOMACY)}, {join([q('diplo/'), minus(size(DIPLOMACY)), q('/b')])}, 'empty:diplomacy')")]))
    return '\n'.join((bridge, notifier(session, 'diplo', size(DIPLOMACY), 'newdiplo', 'diplomacy', 'Nuevo aviso diplomático'),
                      roots, f'''widget = {{ name = {s.p}diplomacy size = {{ 1 1 }} alwaystransparent = yes
        visible = "[And({s.live}, {s.cat_is(DIPLOMACY_CATEGORY)})]"
        datamodel = "[{DIPLOMACY}]"
        item = {{ widget = {{ name = {s.p}diplo size = {{ 1 1 }} alwaystransparent = yes
            {item}
        }} }}
    }}'''))


def hud_widgets() -> str:
    return SHEET.hud_widgets()


SHORTCUTS = ('_up', '_down', 'zoom_in', 'zoom_out', '_alt_v', '_shift_v', '_delete', '_shift_delete')


def adapt_hud(source: str, session: str) -> str:
    """Panel (notifications_suggestions), alertas (ingame_topbar) y foco (meta_info) en hud.gui."""
    tree = parse(source)
    roots = {b.get('name'): b for b in tree.children if b.get('name') in ('meta_info', 'ingame_topbar')}
    panels = [b for b in tree.children if b.kind == 'notifications_suggestions']
    if set(roots) != {'meta_info', 'ingame_topbar'} or len(panels) != 1:
        raise ValueError('Raíces nativas del panel de Pistas no reconocidas.')
    if 'notifications_alerts = {' not in source:
        raise ValueError('Alertas nativas no reconocidas en hud.gui.')
    for shortcut in ('_delete', '_shift_delete'):
        if any(p.key == 'shortcut' and p.value.strip('"') == shortcut for b in tree.descendants() for p in b.properties):
            raise ValueError(f'El HUD nativo ya usa el atajo {shortcut}.')
    # Run 143a6d8b: con el panel abierto Alt+R abría la Fe (hud_faith gana a mark_actions_read).
    # Se cede con enabled mientras el panel tiene el foco (regla de cesión de atajos).
    faith = [b for b in tree.descendants() if any(p.key == 'shortcut' and p.value.strip('"') == 'hud_faith' for p in b.properties)]
    if len(faith) != 2 or any(b.get('enabled') is not None for b in faith):
        raise ValueError('Receptores nativos de hud_faith no reconocidos.')
    ceded = [(p.start, p.start, f'enabled = "[Not({FOCUS})]"\n\t\t\t\t')
             for b in faith for p in b.properties if p.key == 'shortcut']
    return apply_edits(source, ceded + [
        (roots['ingame_topbar'].closing, roots['ingame_topbar'].closing, '\n' + alert_widgets(session) + '\n' + diplomacy_widgets(session)),
        (panels[0].closing, panels[0].closing, '\n' + panel_widgets(session)),
        (roots['meta_info'].closing, roots['meta_info'].closing, '\n' + hud_widgets())])


def build(game: Path, hud: str, session: str, bindings: dict[str, str]) -> tuple[str, dict[str, str]]:
    """Generación del panel para build_mod: contrato de las plantillas y HUD adaptado."""
    verify_templates((game / 'game/gui/hud_notification_templates.gui').read_text(encoding='utf-8-sig'))
    return adapt_hud(hud, session), {}


def verify_templates(source: str) -> None:
    """Contrato con hud_notification_templates.gui: lo que el mod reproduce del panel."""
    for marker in ('type notifications_suggestions = widget', 'onclick = "[ActionItemHandler.ToggleList]"',
                   'shortcut = "action_list"', 'visible = "[ActionItemHandler.IsListVisible]"',
                   'onclick = "[ActionItemHandler.ResetAllDismissed]"', 'shortcut = mark_actions_read',
                   f'datamodel = "[{TOP}]"', 'datacontext = "[GuiActionItem.GetFirstVisibleActionItem]"',
                   f'datamodel = "[{CHILDREN}]"', 'datacontext = "[GuiActionImportantActionItem.GetImportantAction]"',
                   'onclick = "[ImportantActionItem.OnClick]"', 'onrightclick = "[ImportantActionItem.Dismiss]"',
                   'onclick = "[GuiActionItem.OnClick]"', 'onrightclick = "[GuiActionItem.Dismiss]"',
                   f'datamodel = "[{ALERTS}]"', 'onclick = "[GUIAlertItem.OnClick]"',
                   'onrightclick = "[GUIAlertItem.OnRightClick]"', 'trigger_when = "[GUIAlertItem.IsRemoving]"',
                   f'datamodel = "[{DIPLOMACY}]"', 'visible = "[DiplomaticItem.IsVisible]"',
                   'onclick = "[DiplomaticItem.OnClick]"', 'trigger_when = "[DiplomaticItem.IsRemoving]"',
                   'tooltip = "DIPLOMATIC_ITEM_TOOLTIP"'):
        if marker not in source:
            raise ValueError(f'Panel de Pistas nativo no reconocido: {marker}')
    for shortcut in SHORTCUTS:
        if f'shortcut = "{shortcut}"' in source or f'shortcut = {shortcut}\n' in source:
            raise ValueError(f'El panel nativo ya usa el atajo {shortcut}.')


def contract() -> dict[str, object]:
    return dict(enabled=True, protocol=PROTOCOL, window='notifications_suggestions', focus='suggestions',
                categories={c.key: 'fixed' for c in CATEGORIES}, notices=list(NOTICES), opened='ActionItemHandler.IsListVisible',
                shortcuts={'toggle': 'Tab (nativo)', 'items': 'Arriba/Abajo', 'categories': 'Re Pág/Av Pág',
                           'activate': 'Intro (acción nativa; en un grupo, desplegar o plegar)',
                           'dismiss': 'Supr (no en Diplomacia)', 'reset': 'Mayús+Supr', 'read_all': 'Alt+R (nativo)',
                           'repeat': 'Alt+V', 'detail': 'Shift+V', 'close': 'Escape o Tab (nativo)'},
                campaign_notices=['newtip', 'newalert', 'newdiplo'], marks_read_on_focus=False,
                script_effects=False, human_validation=False)
