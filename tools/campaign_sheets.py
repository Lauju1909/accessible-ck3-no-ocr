"""Registro de las hojas de campaña (F1, F2, Pistas…) y relaciones derivadas.

Una hoja nueva añade aquí una línea y su módulo. De este registro salen las
condiciones de apertura, los traspasos directos entre hojas (peers), la cesión
ante ventanas nativas, la ventana de la pila (window_navigation.PARENTS), el
buzón del emisor único (event_accessibility.OUTBOXES), la limpieza al volver al
menú, la generación en build_mod y la entrada «sheets» del manifiesto que lee la
compañera. Antes cada hoja se registraba a mano en unos diez archivos
(docs/evaluacion-reutilizacion-2026-10-10.md).

Capas, de abajo arriba:
- maintab: pestañas principales del HUD (F2…F8) y el detalle de una decisión;
  comparten hueco. Si hubiera dos abiertas, gana la registrada antes (el detalle
  va primero porque se abre encima de las demás).
- sidebar: ficha lateral (F1), encima de las pestañas principales.
- dialog (0.3.7): ventanas que el juego abre encima de F1 (confirmaciones,
  interacciones, matrimonio; 0.3.9: propuestas recibidas y memorias; 0.3.10: mensajes;
  0.4.1: declarar guerra y Ver guerra; 0.4.2: llamar a la guerra e intervenir; 0.4.3: estilo
  de vida y enfoque de educación). Run
  2b0c6604: Intro sobre una pista abrió F1 y «Negociar alianza» a la vez.
- panel: panel de Pistas; encima de todo cuando es lo último abierto
  (aac_sg_top, por flancos en suggestions_panel.order_widget).
- pause (0.6.1): menú de pausa (Escape). Es modal y lo abre el motor: su apertura es IsPauseMenuShown, que
  silencia ya a todas las demás hojas, así que no toma ni devuelve el foco de campaña y no entra en las
  relaciones del registro (peers, capas, cesión ante ventanas nativas).

Módulo de solo datos: no importa los módulos de las hojas, para que
window_navigation y event_accessibility lo lean sin ciclos.
"""
from __future__ import annotations

from dataclasses import dataclass
import importlib

from gui_expr import any_of

LAYERS = ('maintab', 'sidebar', 'dialog', 'panel', 'pause')
PAUSE_SUBMENU = "GetVariableSystem.HasValue('pause_submenu', "

# Clases de ventana del motor que una hoja puede declarar como propias (SheetSpec.classes).
CLASSES = ('IsCenterWindowOpen', 'IsInteractionConfirmationWindowOpen')
# 0.4.1 (run 81c11cf2, sonda AACZ1: «C1 … M1» con declarar guerra abierta): declarar guerra es además
# una confirmación de interacción en el mapa. Sin declararla, la cesión ante ventanas nativas contaba
# su propia ventana y la hoja no tomaba nunca el foco («Ventana del juego sin lectura»).
MAP_CLASS = 'IsMapInteractionConfirmationWindowOpen'
ALL_CLASSES = (*CLASSES, MAP_CLASS)
# 0.4.3: el estilo de vida ocupa toda la pantalla (size = { 100% 100% }) y podría activar la clase de
# pantalla completa, que contaba siempre: la hoja cedería ante su propia ventana (lección de 0.4.1).
FULL_CLASS = 'IsFullScreenWindowOpen'
DECLARABLE = (*ALL_CLASSES, FULL_CLASS)
# Foco «native»: una hoja cedió a una ventana del juego sin lectura. No anuncia «Campaña»
# (run 8fbe4763: lo decía encima del aviso) y las hojas pueden tomarlo como de Campaña.
FREE_FOCUS = ("Or(GetVariableSystem.HasValue('aac_campaign_focus', 'campaign'), "
              "GetVariableSystem.HasValue('aac_campaign_focus', 'native'))")


@dataclass(frozen=True)
class SheetSpec:
    focus: str                  # valor de aac_campaign_focus y nombre del buzón en el emisor
    window: str                 # ventana de la pila y superficie de la compañera
    prefix: str                 # variables de la hoja ('aac_cs_')
    protocol: str               # 'AACF1'
    outbox: str
    raw: str                    # ventana nativa abierta, observable desde meta_info
    layer: str
    module: str                 # módulo del generador (build, contract, VARIABLES)
    manifest: str               # clave de su contrato en aac-manifest.json
    source: str                 # procedencia en reader.jsonl
    # Con una ventana nativa sin lectura encima (NATIVE_BLOCKER) cede el foco y avisa.
    yields: bool = False
    # Lado en que el motor clasifica la ventana nativa; se excluye de ese lado en
    # NATIVE_BLOCKER. Sonda del run 2f0b0095: F1 es izquierda y las pestañas principales
    # (F2…F8) son derechas. «any» la excluye de todas las clases laterales (detalle de una
    # decisión, sin clasificación comprobada).
    side: str = 'left'
    extra_outboxes: tuple[tuple[str, str], ...] = ()
    # 0.3.7: clases centrales que la ventana puede activar (run 7cfbfa4b, sonda AACZ1: la
    # interacción y el matrimonio activan IsInteractionConfirmationWindowOpen). Mientras está
    # abierta no cuentan en NATIVE_BLOCKER: ni ella ni las hojas de debajo ceden por ella.
    classes: tuple[str, ...] = ()
    # 0.4.1 (run 6c496b86): la ventana saca al juego del modo normal de la interfaz
    # (IsDefaultGUIMode). meta_info, donde viven el emisor, la sonda y la toma del foco de
    # todas las hojas, se oculta en los otros modos: mientras esta ventana está abierta se
    # mantiene visible (main_tab_sheet.keep_meta_info).
    gui_mode: bool = False
    # Permite evaluar una ficha desde el diálogo sin cerrarlo ni olvidar su cursor.
    character_inspection: str | None = None
    # 0.6.2: hoja de una ventana hija del menú de pausa (capa «pause»): valor de pause_submenu, la variable que
    # el propio juego fija al terminar el _show de guardar, cargar y configuración y borra al terminar su _hide.
    submenu: str | None = None

    @property
    def tag(self) -> str:
        """'cs' de 'aac_cs_': nombre corto en las variables de otras hojas (aac_sg_cs_was)."""
        return self.prefix[len('aac_'):-1]

    def load(self):
        return importlib.import_module(self.module)


def open_now(sheet: SheetSpec) -> str:
    """Apertura efectiva de la hoja calculada en su último pulso del HUD (Sheet.hud_widgets)."""
    return f"GetVariableSystem.HasValue('{sheet.prefix}open_now', 'yes')"


class Registry:
    """Relaciones entre las hojas registradas; todo se deriva del orden y de la capa."""

    def __init__(self, sheets: tuple[SheetSpec, ...]) -> None:
        for name in ('focus', 'window', 'prefix', 'protocol', 'outbox', 'module', 'manifest'):
            values = [getattr(s, name) for s in sheets]
            if len(values) != len(set(values)):
                raise ValueError(f'Hojas con {name} repetido.')
        if any(s.layer not in LAYERS or s.side not in ('left', 'right', 'any') or set(s.classes) - set(DECLARABLE)
               for s in sheets):
            raise ValueError('Capa, lado o clase de hoja desconocidos.')
        if [s.layer for s in sheets].count('panel') != 1:
            raise ValueError('El registro necesita exactamente un panel.')
        if not any(s.layer != 'panel' for s in sheets):
            raise ValueError('El registro necesita alguna hoja además del panel.')
        self.sheets = sheets
        self.panel = self.layer('panel')[0]
        self.panel_top = f"And({self.panel.raw}, GetVariableSystem.HasValue('{self.panel.prefix}top', 'yes'))"
        under = [s for s in sheets if s.layer not in ('panel', 'pause')]
        # Hojas bajo el panel (fichas y pestañas principales), en orden de registro.
        self.sheets_raw = any_of([s.raw for s in under])
        left = any_of([s.raw for s in under if s.side in ('left', 'any')] or ["'(bool)no'"])
        # Run 2f0b0095 (sonda AACZ1): las pestañas principales solo activan IsRightWindowOpen.
        # Las hojas derechas se excluyen de esa clase; las subventanas derechas y las derechas
        # sin barra siguen contando (p. ej. «Nombrar médico personal» con la Corte, run 8fbe4763),
        # salvo para las hojas de lado «any», aún sin clasificar.
        right = [s.raw for s in under if s.side in ('right', 'any')]
        unclassified = [s.raw for s in under if s.side == 'any']

        def side(check: str, sheets: list[str]) -> str:
            return f'And({check}, Not({any_of(sheets)}))' if sheets else check

        def own(check: str) -> str:
            return side(check, [s.raw for s in under if check in s.classes])
        # Run 2b0c6604: Intro sobre una pista abrió «Negociar alianza» (ventana central sin
        # accesibilidad); el panel conservó el foco y el siguiente Intro lo recibió el botón
        # primario nativo (shortcut confirm) mientras el mod leía el panel. Con una ventana
        # central o de confirmación de interacción abierta, la hoja cede el foco y sus teclas.
        # Run 8fbe4763: «Nombrar médico personal» con la Corte (ventana derecha) no era central.
        # Las izquierdas cuentan salvo las hojas registradas, que tienen su propia lectura.
        self.native_blocker = (
            f"Or({own('IsCenterWindowOpen')}, Or({own('IsInteractionConfirmationWindowOpen')}, "
            f"Or({own(MAP_CLASS)}, "
            f"Or({side('IsRightWindowOpen', right)}, Or({side('IsRightSubwindowOpen', unclassified)}, "
            f"Or({side('IsRightWindowNoSidebarOpen', unclassified)}, "
            f"Or({own(FULL_CLASS)}, And(IsLeftWindowOpen, Not({left})))))))))")

    def spec(self, focus: str) -> SheetSpec:
        return next(s for s in self.sheets if s.focus == focus)

    def layer(self, name: str) -> tuple[SheetSpec, ...]:
        return tuple(s for s in self.sheets if s.layer == name)

    def opened(self, sheet: SheetSpec) -> str:
        """Apertura efectiva: la ventana está abierta y nada de su capa o superior la tapa."""
        if sheet.layer == 'pause':
            return sheet.raw
        if sheet.layer == 'panel':
            return (f"And({sheet.raw}, And(Not({self.native_blocker}), Or(GetVariableSystem.HasValue('{sheet.prefix}top', 'yes'), "
                    f"Not({self.sheets_raw}))))")
        same = self.layer(sheet.layer)
        earlier = [s.raw for s in same[:same.index(sheet)]]
        # Las capas superiores (salvo el panel, que decide por aac_sg_top) la tapan.
        above = [f'And({s.raw}, Not({s.character_inspection}))'
                 if sheet.focus == 'character' and s.character_inspection else s.raw
                 for s in self.sheets if s.layer not in ('panel', 'pause') and LAYERS.index(s.layer) > LAYERS.index(sheet.layer)]
        rest = f'Not({self.panel_top})'
        if sheet.character_inspection:
            rest = f'And(Not(And({sheet.character_inspection}, {self.spec("character").raw})), {rest})'
        if above:
            rest = f'And(Not({any_of(above)}), {rest})'
        if earlier:
            rest = f'And(Not({any_of(earlier)}), {rest})'
        if sheet.yields:
            rest = f'And(Not({self.native_blocker}), {rest})'
        return f'And({sheet.raw}, {rest})'

    def peers(self, sheet: SheetSpec) -> tuple[tuple[str, str], ...]:
        """(foco, apertura) de las demás hojas: traspaso directo sin «Campaña» intermedia.

        0.3.6: la apertura de cada hoja la calcula solo su propio HUD al principio de
        su pulso (<prefijo>open_now); las demás leen esa variable. Antes cada hoja
        repetía la apertura completa de todas las otras (9 × 8 con nueve hojas, y
        cuadrático con cada hoja nueva). El margen de dos pulsos del cierre cubre el
        desfase de un pulso entre hojas.
        """
        if sheet.layer == 'pause':
            return ()
        return tuple((s.focus, open_now(s)) for s in self.sheets if s is not sheet and s.layer != 'pause')

    def any_opened(self) -> str:
        """Alguna hoja tiene la ventana abierta y efectiva (el panel primero), según su último pulso.

        0.7.14 (docs/pico-memoria-arranque-0.7.14.md): antes repetía la apertura completa de cada hoja
        (NATIVE_BLOCKER y las hojas anteriores en cada una): dos expresiones de 1,1 MB en
        suggestions_panel.native_widget, cuadráticas en el número de hojas, que llevaban el pico de memoria
        de arranque de CK3 a 28,8 GB (8,6-8,9 GB sin ellas). Lee <prefijo>open_now, como peers desde 0.3.6;
        el desfase de un pulso lo cubren los dos pulsos que espera native_widget.
        """
        return any_of([open_now(self.panel), *(open_now(s) for s in self.sheets
                                               if s is not self.panel and s.layer != 'pause')])

    def parents(self) -> dict[str, list[str]]:
        return {s.window: ['campaign'] for s in self.sheets}

    def outboxes(self) -> tuple[tuple[str, str], ...]:
        return tuple(box for s in self.sheets for box in ((s.focus, s.outbox), *s.extra_outboxes))


# Run 21999dba (0.3.5): F3…F8 no tomaron nunca el foco. Ceden ante ventanas nativas
# y se habían declarado izquierdas como F2, cuya clasificación nunca se había
# comprobado (F2 no cede). La sonda de ventanas del run 2f0b0095 lo confirmó: las
# pestañas principales activan IsRightWindowOpen (R1) y F1 IsLeftWindowOpen (L1).
MAIN_TAB_SIDE = 'right'
# 0.3.8 (sonda, sesión 438c4dd5): la barra se dibuja con su raíz mostrada (_show/_hide de
# outliner_window, que siguen Q) y sin ventana derecha; la marca de su contenido no sirve.
OUTLINER_DRAWN = "And(GetVariableSystem.HasValue('aac_ol_shown', 'yes'), Not(IsRightWindowOpen))"
SHEETS = (
    SheetSpec('character', 'character_sheet', 'aac_cs_', 'AACF1', 'aac_character_outbox',
              "GetVariableSystem.HasValue('aac_cs_open', 'yes')", 'sidebar', 'character_sheet', 'character_sheet',
              'native-character-window/',
              # 0.3.8: desde el menú de interacciones se abren ventanas aún sin lectura (declarar
              # guerra, conceder títulos…) encima de F1; su Intro sería de la ventana. F1 cede.
              yields=True),
    # 0.3.5: el detalle de una decisión se abre encima de Decisiones (F8) y de cualquier
    # pestaña principal (también desde una pista): va antes que ellas. Su ventana es
    # movible y de capa media, sin clasificación comprobada: se excluye de los dos lados
    # para que no se bloquee a sí misma. Run 71ff5cda: no se instaló (faltaba en el
    # inventario de dev-common.ps1). Run 40fddfa9: CK3 falló al cerrarlo con Escape cuando el
    # HUD consultaba IsGameViewOpen('decision_detail'), que el juego no usa nunca; la apertura
    # mira solo sus _show/_hide nativos, como F1.
    # 0.3.6 (run 8311c665): confirmaciones del juego (base_dialog): «Despedir consejero» al
    # reemplazar a un vasallo poderoso. 0.3.7: capa de diálogos, también encima de F1.
    SheetSpec('game_dialog', 'game_dialog_sheet', 'aac_gd_', 'AACG1', 'aac_game_dialog_outbox',
              "GetVariableSystem.HasValue('aac_gd_open', 'yes')", 'dialog', 'game_dialog_sheet', 'game_dialog_sheet',
              'native-game-dialog-window/', side='any'),
    # 0.3.9: propuestas que te hace el juego (aparecen solas, encima de cualquier hoja). Run
    # 12f7e8cf: activan las clases centro e interacción (C1 I1), que no las bloquean. Van antes
    # que la interacción: si llegan con una abierta, se leen primero. Apertura por latido.
    SheetSpec('proposal', 'proposal_sheet', 'aac_pr_', 'AACPR1', 'aac_proposal_outbox',
              "GetVariableSystem.HasValue('aac_pr_open', 'yes')", 'dialog', 'proposal_sheet', 'proposal_sheet',
              'native-proposal-window/', yields=True, side='any', classes=CLASSES),
    SheetSpec('marriage_proposal', 'marriage_proposal_sheet', 'aac_pm_', 'AACPM1', 'aac_marriage_proposal_outbox',
              "GetVariableSystem.HasValue('aac_pm_open', 'yes')", 'dialog', 'marriage_proposal_sheet',
              'marriage_proposal_sheet', 'native-marriage-proposal-window/', yields=True, side='any', classes=CLASSES),
    SheetSpec('call_ally_proposal', 'call_ally_proposal_sheet', 'aac_pg_', 'AACPG1', 'aac_call_ally_proposal_outbox',
              "GetVariableSystem.HasValue('aac_pg_open', 'yes')", 'dialog', 'call_ally_proposal_sheet',
              'call_ally_proposal_sheet', 'native-call-ally-proposal-window/', yields=True, side='any', classes=CLASSES),
    # 0.3.7: interacción genérica (514 de 558 interacciones, 87 pistas) y matrimonio. Se abren
    # con F1 o una pista debajo; su apertura es un latido (main_tab_sheet.beat) y su clase de
    # ventana, sin comprobar, no las bloquea.
    SheetSpec('transfer_vassal', 'transfer_vassal_sheet', 'aac_tv_', 'AACTV1', 'aac_transfer_vassal_outbox',
              "GetVariableSystem.HasValue('aac_tv_open', 'yes')", 'dialog', 'transfer_vassal_sheet',
              'transfer_vassal_sheet', 'native-transfer-vassal-window/', yields=True, side='any', classes=ALL_CLASSES,
              gui_mode=True),
    SheetSpec('vassal_contract', 'vassal_contract_sheet', 'aac_vc_', 'AACVC1', 'aac_vassal_contract_outbox',
              "GetVariableSystem.HasValue('aac_vc_open', 'yes')", 'dialog', 'vassal_contract_sheet',
              'vassal_contract_sheet', 'native-vassal-contract-window/', yields=True, side='any', classes=ALL_CLASSES,
              gui_mode=True),
    SheetSpec('interaction', 'interaction_sheet', 'aac_ia_', 'AACB1', 'aac_interaction_outbox',
              "GetVariableSystem.HasValue('aac_ia_open', 'yes')", 'dialog', 'interaction_sheet', 'interaction_sheet',
              'native-interaction-window/', yields=True, side='any', classes=CLASSES),
    SheetSpec('marriage', 'marriage_sheet', 'aac_mg_', 'AACH1', 'aac_marriage_outbox',
              "GetVariableSystem.HasValue('aac_mg_open', 'yes')", 'dialog', 'marriage_sheet', 'marriage_sheet',
              'native-marriage-window/', yields=True, side='any', classes=CLASSES,
              character_inspection="GetVariableSystem.HasValue('aac_mg_inspecting', 'yes')"),
    # 0.3.8: menú de interacciones de un personaje (Mayús+Intro). Sonda de la sesión 438c4dd5:
    # no activa ninguna clase de ventana; su apertura es un latido en la raíz.
    SheetSpec('interaction_menu', 'interaction_menu_sheet', 'aac_im_', 'AACJ1', 'aac_interaction_menu_outbox',
              "GetVariableSystem.HasValue('aac_im_open', 'yes')", 'dialog', 'interaction_menu_sheet',
              'interaction_menu_sheet', 'native-interaction-menu/', yields=True, side='any'),
    # 0.3.9: memorias de un personaje (elemento «Memorias» de F1). Sin _show/_hide propios: latido,
    # como el menú. Clase de ventana sin comprobar: las centrales no la bloquean.
    SheetSpec('memories', 'memories_sheet', 'aac_me_', 'AACME1', 'aac_memories_outbox',
              "GetVariableSystem.HasValue('aac_me_open', 'yes')", 'dialog', 'memories_sheet', 'memories_sheet',
              'native-memories-window/', yields=True, side='any', classes=CLASSES),
    # 0.5: lista de muertes (Intro sobre «Muertes» en F1). Latido, como memorias (la instancia no tiene
    # _show/_hide); clase de ventana sin comprobar: las centrales no la bloquean.
    SheetSpec('kill_list', 'kill_list_sheet', 'aac_kl_', 'AACKL1', 'aac_kill_list_outbox',
              "GetVariableSystem.HasValue('aac_kl_open', 'yes')", 'dialog', 'kill_list_sheet', 'kill_list_sheet',
              'native-kill-list-window/', yields=True, side='any', classes=CLASSES),
    # 0.5.7: casa y dinastía (Intro sobre «Casa» o «Dinastía» en F1, el botón de casa del HUD o la lista de casas) y la lista
    # de miembros que abre desde ella (va antes: encima de la casa, la que va antes gana el foco). Sonda AACZ1 (sesión
    # del 17 de octubre de 2026): la casa activa solo IsLeftWindowOpen y la lista de miembros además IsCenterWindowOpen;
    # ninguna cambia el modo de la interfaz.
    # 0.5.8: fase 2 de casa y dinastía. Legados, aspiración de casa e historia de una relación se abren encima de la casa
    # (van antes que ella). Sonda AACZ1 (17 de octubre de 2026): los legados activan solo IsLeftWindowOpen y no cambian el
    # modo, aunque ocupan toda la pantalla; la aspiración y la historia, sin comprobar (se declaran todas las clases). La
    # historia de relación no tiene _show/_hide propios: latido.
    SheetSpec('title_election', 'title_election_sheet', 'aac_te_', 'AACTE1', 'aac_title_election_outbox',
              "GetVariableSystem.HasValue('aac_te_open', 'yes')", 'dialog', 'title_election_sheet',
              'title_election_sheet', 'native-title-election-window/', yields=True, side='any', classes=ALL_CLASSES,
              gui_mode=True),
    # 0.6.7: la vista de un título (Intro sobre un título de iure de la vista de condado, de F1 o de la barra lateral). Es un
    # diálogo: se abre encima de F1 y de la vista de condado. Clase de ventana y modo sin comprobar (sonda AACZ1 pendiente).
    # 0.6.8: pretendientes a un título; se abre desde la vista del título y va encima de ella. Sin _show/_hide propios: latido.
    SheetSpec('claimants', 'claimants_sheet', 'aac_cl_', 'AACCL1', 'aac_claimants_outbox',
              "GetVariableSystem.HasValue('aac_cl_open', 'yes')", 'dialog', 'claimants_sheet', 'claimants_sheet',
              'native-claimants-window/', yields=True, side='any', classes=ALL_CLASSES),
    SheetSpec('title', 'title_sheet', 'aac_ti_', 'AACTI1', 'aac_title_outbox',
              "GetVariableSystem.HasValue('aac_ti_open', 'yes')", 'dialog', 'title_sheet', 'title_sheet',
              'native-title-window/', yields=True, side='any', classes=ALL_CLASSES),
    # 0.6.16: reparto de poder (diarchy_window): se abre desde Mi señorío o con el botón de diarquía y va encima. La sonda AACZ1
    # (24-28 de octubre de 2026) no vio ninguna clase de ventana ni cambio de modo con ella abierta: sin clases. Latido y _show/_hide.
    SheetSpec('diarchy', 'diarchy_sheet', 'aac_dy_', 'AACDC1', 'aac_diarchy_outbox',
              "GetVariableSystem.HasValue('aac_dy_open', 'yes')", 'dialog', 'diarchy_sheet', 'diarchy_sheet',
              'native-diarchy-window/', yields=True, side='any'),
    # 0.6.17: cultura y fe (Intro sobre «Cultura» y «Fe» en F1, la vista de condado o el ledger). Ventanas de barra lateral
    # izquierda (Window_Size_Sidebar) que el juego abre encima de F1 y de la vista de condado; clase de ventana y modo sin
    # comprobar (la sonda AACZ1 lo dirá). Van tras el título y la diarquía: desde la fe se abre la vista de un título.
    SheetSpec('culture', 'culture_sheet', 'aac_cu_', 'AACCU1', 'aac_culture_outbox',
              "GetVariableSystem.HasValue('aac_cu_open', 'yes')", 'dialog', 'culture_sheet', 'culture_sheet',
              'native-culture-window/', yields=True, side='any'),
    # 0.6.18: divergir de la cultura (se abre desde la vista de cultura, que se cierra). Ventana central de 1220x950: clases y modo
    # declarados desde el principio (lección de 0.4.1); la sonda AACZ1 dirá cuáles activa.
    SheetSpec('diverge_culture', 'diverge_culture_sheet', 'aac_dv_', 'AACDV1', 'aac_diverge_culture_outbox',
              "GetVariableSystem.HasValue('aac_dv_open', 'yes')", 'dialog', 'diverge_culture_sheet', 'diverge_culture_sheet',
              'native-diverge-culture-window/', yields=True, side='any', gui_mode=True, classes=DECLARABLE),
    # 0.6.18: crear, modificar o reformar un rito (se abre desde Acciones de la vista de fe, que sigue debajo: va antes que ella).
    SheetSpec('rite_creation', 'rite_creation_sheet', 'aac_rc_', 'AACRC1', 'aac_rite_creation_outbox',
              "GetVariableSystem.HasValue('aac_rc_open', 'yes')", 'dialog', 'rite_creation_sheet', 'rite_creation_sheet',
              'native-rite-creation-window/', yields=True, side='any', gui_mode=True, classes=DECLARABLE),
    # 0.7.2: creencias personales (Ctrl+Alt+R, el botón del HUD o el de la vista de fe, que queda debajo: va antes que ella).
    # Window_Size_MainTab: clases y modo declarados desde el principio (lección de 0.4.1); la sonda AACZ1 dirá cuáles activa.
    SheetSpec('personal_beliefs', 'personal_beliefs_sheet', 'aac_pb_', 'AACPB1', 'aac_personal_beliefs_outbox',
              "GetVariableSystem.HasValue('aac_pb_open', 'yes')", 'dialog', 'personal_beliefs_sheet', 'personal_beliefs_sheet',
              'native-personal-beliefs-window/', yields=True, side='any', classes=DECLARABLE, gui_mode=True),
    SheetSpec('faith', 'faith_sheet', 'aac_fh_', 'AACFH1', 'aac_faith_outbox',
              "GetVariableSystem.HasValue('aac_fh_open', 'yes')", 'dialog', 'faith_sheet', 'faith_sheet',
              'native-faith-window/', yields=True, side='any'),
    SheetSpec('domicile', 'domicile_sheet', 'aac_dm_', 'AACDM1', 'aac_domicile_outbox',
              "GetVariableSystem.HasValue('aac_dm_open', 'yes')", 'dialog', 'domicile_sheet',
              'domicile_sheet', 'native-domicile-window/', yields=True, side='any', classes=DECLARABLE, gui_mode=True),
    SheetSpec('legacy', 'legacy_sheet', 'aac_lg_', 'AACLG1', 'aac_legacy_outbox',
              "GetVariableSystem.HasValue('aac_lg_open', 'yes')", 'dialog', 'legacy_sheet', 'legacy_sheet',
              'native-legacy-window/', yields=True, side='any'),
    SheetSpec('house_aspiration', 'house_aspiration_sheet', 'aac_ha_', 'AACHA1', 'aac_house_aspiration_outbox',
              "GetVariableSystem.HasValue('aac_ha_open', 'yes')", 'dialog', 'house_aspiration_sheet',
              'house_aspiration_sheet', 'native-house-aspiration-window/', yields=True, side='any', classes=ALL_CLASSES),
    SheetSpec('house_relation_history', 'house_relation_history_sheet', 'aac_hr_', 'AACHR1',
              'aac_house_relation_history_outbox', "GetVariableSystem.HasValue('aac_hr_open', 'yes')", 'dialog',
              'house_relation_history_sheet', 'house_relation_history_sheet', 'native-house-relation-history-window/',
              yields=True, side='any', classes=ALL_CLASSES),
    SheetSpec('house_members', 'house_members_sheet', 'aac_hm_', 'AACHM1', 'aac_house_members_outbox',
              "GetVariableSystem.HasValue('aac_hm_open', 'yes')", 'dialog', 'house_members_sheet', 'house_members_sheet',
              'native-house-members-window/', yields=True, side='any', classes=CLASSES),
    SheetSpec('house', 'house_sheet', 'aac_ho_', 'AACHO1', 'aac_house_outbox',
              "GetVariableSystem.HasValue('aac_ho_open', 'yes')", 'dialog', 'house_sheet', 'house_sheet',
              'native-house-window/', yields=True, side='any'),
    # 0.3.10: Configuración de mensajes (tecla M), pestaña Registro de mensajes. Ventana centrada
    # que puede abrirse encima de F1 o de una pestaña; clase sin comprobar: las centrales no la bloquean.
    SheetSpec('messages', 'messages_sheet', 'aac_ms_', 'AACMS1', 'aac_messages_outbox',
              "GetVariableSystem.HasValue('aac_ms_open', 'yes')", 'dialog', 'messages_sheet', 'messages_sheet',
              'native-messages-window/', yields=True, side='any', classes=CLASSES),
    # 0.4.3: estilo de vida (Ctrl+Mayús+L o el elemento «Estilo de vida» de F1, el botón del HUD o una
    # alerta de Pistas) y enfoque de educación de un niño (la misma tecla). Latido y _show/_hide; sus
    # clases y el modo de la interfaz se declaran desde el principio (lección de 0.4.1): el estilo de
    # vida ocupa toda la pantalla.
    SheetSpec('lifestyle', 'lifestyle_sheet', 'aac_ls_', 'AACLS1', 'aac_lifestyle_outbox',
              "GetVariableSystem.HasValue('aac_ls_open', 'yes')", 'dialog', 'lifestyle_sheet', 'lifestyle_sheet',
              'native-lifestyle-window/', yields=True, side='any', gui_mode=True, classes=DECLARABLE),
    SheetSpec('education_focus', 'education_focus_sheet', 'aac_ef_', 'AACEF1', 'aac_education_focus_outbox',
              "GetVariableSystem.HasValue('aac_ef_open', 'yes')", 'dialog', 'education_focus_sheet',
              'education_focus_sheet', 'native-education-focus-window/', yields=True, side='any', gui_mode=True,
              classes=DECLARABLE),
    # 0.4: vecinos del señorío (Ctrl+Mayús+G en F1). Menú propio sin ventana del juego: lo abre la
    # tecla y lo mantiene un latido dentro de la ficha (aac_nb_on); va encima de F1 y cede ante
    # ventanas del juego sin lectura.
    SheetSpec('neighbors', 'neighbors_sheet', 'aac_nb_', 'AACNB1', 'aac_neighbors_outbox',
              "GetVariableSystem.HasValue('aac_nb_open', 'yes')", 'dialog', 'neighbors_sheet', 'neighbors_sheet',
              'aac-neighbors-menu/', yields=True, side='any'),
    # 0.4.1: declarar guerra (interacción con ventana propia) y Ver guerra / Ofrecer paz (Alt+W, la
    # lista de guerras o el menú de interacciones). Van tras el menú de interacciones: Mayús+Intro
    # sobre un participante abre el menú encima y el menú se lee primero. Apertura por latido; su
    # clase de ventana no se ha comprobado (la sonda AACZ1 la dirá): las centrales no las bloquean.
    SheetSpec('declare_war', 'declare_war_sheet', 'aac_dw_', 'AACDW1', 'aac_declare_war_outbox',
              "GetVariableSystem.HasValue('aac_dw_open', 'yes')", 'dialog', 'declare_war_sheet', 'declare_war_sheet',
              'native-declare-war-window/', yields=True, side='any', gui_mode=True, classes=ALL_CLASSES),
    # 0.4.2: llamar a la guerra e intervenir en una guerra (dos ventanas de interacción, una hoja).
    # Antes que Ver guerra: desde sus participantes, el menú de interacciones las abre encima. Clases
    # y modo de la interfaz declarados desde el principio, como declarar guerra (decisión del jugador:
    # en 0.4.1 se perdieron dos pruebas por no tenerlos); la sonda AACZ1 dirá cuáles activan.
    SheetSpec('war_choice', 'war_choice_sheet', 'aac_cw_', 'AACCW1', 'aac_war_choice_outbox',
              "GetVariableSystem.HasValue('aac_cw_open', 'yes')", 'dialog', 'war_choice_sheet', 'war_choice_sheet',
              'native-war-choice-window/', yields=True, side='any', gui_mode=True, classes=ALL_CLASSES),
    SheetSpec('war_overview', 'war_overview_sheet', 'aac_wo_', 'AACWO1', 'aac_war_overview_outbox',
              "GetVariableSystem.HasValue('aac_wo_open', 'yes')", 'dialog', 'war_overview_sheet', 'war_overview_sheet',
              'native-war-overview-window/', yields=True, side='any', gui_mode=True, classes=CLASSES),
    # 0.7.13 (docs/memoria-resumen-batalla-0.7.13.md): resumen de batalla otra vez en el registro. Desde 0.7.11 estaba fuera
    # porque el arranque se quedaba sin memoria; medido tras 0.7.12 aporta unos 0,4 GB al pico de arranque.
    SheetSpec('battle_summary', 'battle_summary_sheet', 'aac_bs_', 'AACBS1', 'aac_battle_summary_outbox',
              "GetVariableSystem.HasValue('aac_bs_open', 'yes')", 'dialog', 'battle_summary_sheet', 'battle_summary_sheet',
              'native-battle-summary-window/', yields=True, side='any', gui_mode=True, classes=ALL_CLASSES),
    # 0.6.9: lecciones del tutorial y consejos reactivos (tutorial_window). Ventana no modal que sigue abierta mientras se
    # juega: la hoja solo se abre con Ctrl+Mayús+T (aac_lc_open) y las demás funcionan con la lección a la vista. Se ve con
    # Tutorial.ShouldBeVisible y no activa ninguna clase de ventana central (el run 6b4e6e37 no cedió ante ella).
    SheetSpec('lesson', 'lesson_sheet', 'aac_lc_', 'AACLC1', 'aac_lesson_outbox',
              "GetVariableSystem.HasValue('aac_lc_open', 'yes')", 'dialog', 'lesson_sheet', 'lesson_sheet',
              'native-lesson-window/', yields=True, side='any'),
    # 0.7.16: planificador de actividades (window_activity_planner.gui), encima de todo lo de actividades. Sesión f7cca971:
    # tras abrirlo no salió ninguna sonda AACZ1 más; cambia el modo de la interfaz (gui_mode). Ocupa toda la pantalla.
    SheetSpec('activity_planner', 'activity_planner_sheet', 'aac_pn_', 'AACPN1', 'aac_activity_planner_outbox',
              "GetVariableSystem.HasValue('aac_pn_open', 'yes')", 'maintab', 'activity_planner_sheet', 'activity_planner_sheet',
              'native-activity-planner-window/', yields=True, side='any', gui_mode=True, classes=DECLARABLE),
    # 0.7.15: detalles de una actividad (celebrar e invitación), de window_activity_list.gui; se abren encima de F9 o
    # desde el mapa, la administración y el ciclo dinástico. Apertura por _show/_hide, como el detalle de decisión.
    SheetSpec('activity_host', 'activity_host_sheet', 'aac_ah_', 'AACAH1', 'aac_activity_host_outbox',
              "GetVariableSystem.HasValue('aac_ah_open', 'yes')", 'maintab', 'activity_host_sheet', 'activity_host_sheet',
              'native-activity-host-window/', yields=True, side='any'),
    SheetSpec('activity_invite', 'activity_invite_sheet', 'aac_ai_', 'AACAI1', 'aac_activity_invite_outbox',
              "GetVariableSystem.HasValue('aac_ai_open', 'yes')", 'maintab', 'activity_invite_sheet', 'activity_invite_sheet',
              'native-activity-invite-window/', yields=True, side='any'),
    SheetSpec('decision_detail', 'decision_detail_sheet', 'aac_dd_', 'AACQ1', 'aac_decision_detail_outbox',
              "GetVariableSystem.HasValue('aac_dd_open', 'yes')", 'maintab',
              'decision_detail_sheet', 'decision_detail_sheet', 'native-decision-detail-window/', yields=True, side='any'),
    # 0.6.23: corte real (Mayús+F2, royal_court_window). Ventana a pantalla completa con _show/_hide propios; la abre el HUD, la
    # ficha, el inventario y la vista de idioma. Va tras el detalle de decisión (que ella abre con Celebrar corte y debe ganarle).
    # gui_mode y classes se declaran desde el principio: no consta si la escena 3D cambia el modo de la interfaz.
    SheetSpec('royal_court', 'royal_court_sheet', 'aac_rk_', 'AACRK1', 'aac_royal_court_outbox',
              "GetVariableSystem.HasValue('aac_rk_open', 'yes')", 'maintab', 'royal_court_sheet', 'royal_court_sheet',
              'native-royal-court-window/', yields=True, side='any', gui_mode=True, classes=DECLARABLE),
    # 0.3.6: diálogos con lista de candidatos que se abren encima de F4 y F5 (o desde una
    # pista); como el detalle, su apertura es su _show/_hide y su lado no está comprobado
    # (la sonda AACZ1 lo dirá).
    SheetSpec('council_choice', 'council_choice_sheet', 'aac_pc_', 'AACU1', 'aac_council_choice_outbox',
              "GetVariableSystem.HasValue('aac_pc_open', 'yes')", 'maintab', 'council_choice_sheet', 'council_choice_sheet',
              'native-council-choice-window/', yields=True, side='any'),
    SheetSpec('court_appoint', 'court_appoint_sheet', 'aac_ap_', 'AACX1', 'aac_court_appoint_outbox',
              "GetVariableSystem.HasValue('aac_ap_open', 'yes')", 'maintab', 'court_appoint_sheet', 'court_appoint_sheet',
              'native-court-appoint-window/', yields=True, side='any'),
    # 0.5.2 (fase 2): construcción de edificios y elección del tipo de una posesión nueva, dos ventanas del archivo
    # de la vista de condado que se abren encima de ella (antes que la vista: la que va antes gana el foco).
    # Clase de ventana sin comprobar, como la vista: las centrales no las bloquean.
    # 0.9.0: CK3 1.21 llevó la construcción a la subventana district_view de holding_view (distritos y cola de obras);
    # la hoja está portada y late dentro de ella (county_building_sheet).
    SheetSpec('county_building', 'county_building_sheet', 'aac_cb_', 'AACCB1', 'aac_county_building_outbox',
              "GetVariableSystem.HasValue('aac_cb_open', 'yes')", 'maintab', 'county_building_sheet',
              'county_building_sheet', 'native-county-building-window/', yields=True, side='any', classes=ALL_CLASSES),
    SheetSpec('holding_type', 'holding_type_sheet', 'aac_hy_', 'AACHY1', 'aac_holding_type_outbox',
              "GetVariableSystem.HasValue('aac_hy_open', 'yes')", 'maintab', 'holding_type_sheet', 'holding_type_sheet',
              'native-holding-type-window/', yields=True, side='any', classes=ALL_CLASSES),
    # 0.5.2: vista de condado (holding_view). Se abre desde F2, una pista, Alt+X o Ctrl+Mayús+1…0 y va encima de
    # las pestañas principales (por eso antes que F2…F8) pero debajo de F1: Intro sobre un titular abre su ficha y
    # F1 toma el foco. Clase de ventana sin comprobar: las centrales no la bloquean (la sonda AACZ1 lo dirá).
    SheetSpec('county', 'county_sheet', 'aac_co_', 'AACCO1', 'aac_county_outbox',
              "GetVariableSystem.HasValue('aac_co_open', 'yes')", 'maintab', 'county_sheet', 'county_sheet',
              'native-county-window/', yields=True, side='any', classes=ALL_CLASSES),
    # 0.8.0: ventana de un ejército (army_window, IsGameViewOpen('army')) y de un combate (combat_window,
    # IsGameViewOpen('combat')). Sonda AACZ1 (sesión e75ce1fe, 10 de noviembre de 2026): ninguna activa clase de ventana
    # ni cambia el modo de la interfaz; Escape cierra una por pulsación. Docs/diseno-vista-ejercito-2026-11-10.md.
    SheetSpec('army', 'army_sheet', 'aac_ar_', 'AACAR1', 'aac_army_outbox',
              "IsGameViewOpen('army')", 'maintab', 'army_sheet', 'army_sheet', 'native-army-window/',
              yields=True, side='any'),
    SheetSpec('combat', 'combat_sheet', 'aac_bt_', 'AACBT1', 'aac_combat_outbox',
              "IsGameViewOpen('combat')", 'maintab', 'combat_sheet', 'combat_sheet', 'native-combat-window/',
              yields=True, side='any'),
    # 0.4.4: vista de un regimiento de hombres de armas (Intro sobre un regimiento de F3), encima de F3.
    # Apertura por sus _show/_hide (menatarms_open), como nombrar consejero.
    # 0.4.4: caballeros (Intro sobre «Caballeros» en F3), encima de F3; _show/_hide.
    # 0.4.4: crear un regimiento (Intro sobre «Crear regimiento» en F3), encima de F3; _show/_hide.
    # 0.4.4: levas (Intro sobre «Levas» en F3), encima de F3; _show/_hide.
    # 0.4.4: detalle de una compañía, orden o gobernante contratable (Intro sobre su fila en F3).
    SheetSpec('hired_troop', 'hired_troop_sheet', 'aac_ht_', 'AACHT1', 'aac_hired_troop_outbox',
              "GetVariableSystem.HasValue('aac_ht_open', 'yes')", 'maintab', 'hired_troop_sheet', 'hired_troop_sheet',
              'native-hired-troop-window/', yields=True, side='any'),
    SheetSpec('levy', 'levy_sheet', 'aac_lv_', 'AACLV1', 'aac_levy_outbox',
              "GetVariableSystem.HasValue('aac_lv_open', 'yes')", 'maintab', 'levy_sheet', 'levy_sheet',
              'native-levy-window/', yields=True, side='any'),
    SheetSpec('maa_type', 'maa_type_sheet', 'aac_mt_', 'AACMT1', 'aac_maa_type_outbox',
              "GetVariableSystem.HasValue('aac_mt_open', 'yes')", 'maintab', 'maa_type_sheet', 'maa_type_sheet',
              'native-maa-type-window/', yields=True, side='any'),
    # 0.5: ajustes de los ejércitos automáticos (Intro sobre «Ajustes…» en F3), encima de F3; _show/_hide.
    SheetSpec('army_automation', 'army_automation_sheet', 'aac_au_', 'AACAU1', 'aac_army_automation_outbox',
              "GetVariableSystem.HasValue('aac_au_open', 'yes')", 'maintab', 'army_automation_sheet', 'army_automation_sheet',
              'native-army-automation-window/', yields=True, side='any'),
    SheetSpec('knights', 'knights_sheet', 'aac_kn_', 'AACKN1', 'aac_knights_outbox',
              "GetVariableSystem.HasValue('aac_kn_open', 'yes')", 'maintab', 'knights_sheet', 'knights_sheet',
              'native-knights-window/', yields=True, side='any'),
    SheetSpec('regiment', 'regiment_sheet', 'aac_rg_', 'AACRG1', 'aac_regiment_outbox',
              "GetVariableSystem.HasValue('aac_rg_open', 'yes')", 'maintab', 'regiment_sheet', 'regiment_sheet',
              'native-regiment-window/', yields=True, side='any'),
    # 0.3.7: ventana de cada situación (cinco ventanas, la misma hoja), encima de la lista.
    SheetSpec('situation', 'situation_sheet', 'aac_st_', 'AACY1', 'aac_situation_outbox',
              "GetVariableSystem.HasValue('aac_st_open', 'yes')", 'maintab', 'situation_sheet', 'situation_sheet',
              'native-situation-window/', yields=True, side='any'),
    SheetSpec('realm', 'realm_sheet', 'aac_mr_', 'AACR1', 'aac_realm_outbox',
              "IsGameViewOpen('my_realm')", 'maintab', 'realm_sheet', 'realm_sheet', 'native-my-realm-window/',
              side=MAIN_TAB_SIDE),
    SheetSpec('military', 'military_sheet', 'aac_mv_', 'AACM1', 'aac_military_outbox',
              "IsGameViewOpen('military')", 'maintab', 'military_sheet', 'military_sheet', 'native-military-window/',
              yields=True, side=MAIN_TAB_SIDE),
    SheetSpec('council', 'council_sheet', 'aac_cn_', 'AACC1', 'aac_council_outbox',
              "IsGameViewOpen('council_window')", 'maintab', 'council_sheet', 'council_sheet', 'native-council-window/',
              yields=True, side=MAIN_TAB_SIDE),
    SheetSpec('court', 'court_sheet', 'aac_ct_', 'AACK1', 'aac_court_outbox',
              "IsGameViewOpen('court_window')", 'maintab', 'court_sheet', 'court_sheet', 'native-court-window/',
              yields=True, side=MAIN_TAB_SIDE),
    SheetSpec('intrigue', 'intrigue_sheet', 'aac_ig_', 'AACN1', 'aac_intrigue_outbox',
              "IsGameViewOpen('intrigue_window')", 'maintab', 'intrigue_sheet', 'intrigue_sheet',
              'native-intrigue-window/', yields=True, side=MAIN_TAB_SIDE),
    SheetSpec('decisions', 'decisions_sheet', 'aac_dc_', 'AACO1', 'aac_decisions_outbox',
              "IsGameViewOpen('decisions')", 'maintab', 'decisions_sheet', 'decisions_sheet',
              'native-decisions-window/', yields=True, side=MAIN_TAB_SIDE),
    # 0.7.15: Actividades (F9), pestaña principal derecha que el HUD consulta con IsGameViewOpen.
    SheetSpec('activity_list', 'activity_list_sheet', 'aac_al_', 'AACAL1', 'aac_activity_list_outbox',
              "IsGameViewOpen('activity_list_window')", 'maintab', 'activity_list_sheet', 'activity_list_sheet',
              'native-activity-list-window/', yields=True, side=MAIN_TAB_SIDE),
    # 0.3.7: Facciones (F7) y Situaciones (tecla 0), vistas que el juego consulta en hud.gui.
    SheetSpec('factions', 'factions_sheet', 'aac_fa_', 'AACL1', 'aac_factions_outbox',
              "IsGameViewOpen('factions_window')", 'maintab', 'factions_sheet', 'factions_sheet',
              'native-factions-window/', yields=True, side=MAIN_TAB_SIDE),
    SheetSpec('situations', 'situations_sheet', 'aac_sl_', 'AACV1', 'aac_situations_outbox',
              "IsGameViewOpen('situations')", 'maintab', 'situations_sheet', 'situations_sheet',
              'native-situations-window/', yields=True, side=MAIN_TAB_SIDE),
    # 0.7.4: Pestes (tecla P o Ctrl+3 en Situaciones). El juego no consulta IsGameViewOpen('epidemics') y la ventana no
    # tiene _hide: apertura por latido. Window_Size_MainTab sin clasificación comprobada: lado «any» y modo declarado
    # (lección de 0.4.1; abrirla cambia el modo de mapa a pestes); la sonda AACZ1 dirá qué activa.
    SheetSpec('epidemics', 'epidemics_sheet', 'aac_ep_', 'AACEP1', 'aac_epidemics_outbox',
              "GetVariableSystem.HasValue('aac_ep_open', 'yes')", 'maintab', 'epidemics_sheet', 'epidemics_sheet',
              'native-epidemics-window/', yields=True, side='any', gui_mode=True),
    # 0.4.1: lista de guerras del jugador (Ctrl+Mayús+W). Menú propio con los estandartes de guerra
    # del HUD (InGameBottomBar.GetWarItems, solo en la raíz bottom_bar): lo abre la tecla y lo mantiene
    # un latido en esa raíz. Intro abre Ver guerra encima; al cerrarla se vuelve a la lista.
    SheetSpec('wars', 'wars_sheet', 'aac_wl_', 'AACWL1', 'aac_wars_outbox',
              "GetVariableSystem.HasValue('aac_wl_open', 'yes')", 'maintab', 'wars_sheet', 'wars_sheet',
              'aac-wars-menu/', yields=True, side='any'),
    # 0.3.8: barra lateral (outliner). Siempre visible salvo con Q o una ventana derecha; la
    # hoja solo se abre con Ctrl+Mayús+Q (aac_ol_open) y va la última de su capa: F2…F8 la ocultan.
    SheetSpec('outliner', 'outliner_sheet', 'aac_ol_', 'AACBL1', 'aac_outliner_outbox',
              f"And(GetVariableSystem.HasValue('aac_ol_open', 'yes'), {OUTLINER_DRAWN})", 'maintab', 'outliner_sheet',
              'outliner_sheet', 'native-outliner/', yields=True, side='any'),
    SheetSpec('suggestions', 'suggestions', 'aac_sg_', 'AACA1', 'aac_suggestions_outbox',
              "GetVariableSystem.HasValue('aac_sg_open', 'yes')", 'panel', 'suggestions_panel', 'suggestions_panel',
              'native-suggestions-panel/', yields=True, extra_outboxes=(('notify', 'aac_suggestions_notify'),)),
    # 0.6.1: menú de pausa (Escape). Apertura: IsPauseMenuShown (la sonda 0.3.2 comprobó que el emisor de campaña
    # sigue vivo con el menú abierto). Capa propia: no toma el foco de campaña ni entra en las relaciones de las demás.
    SheetSpec('pause_menu', 'pause_menu_sheet', 'aac_pa_', 'AACPA1', 'aac_pause_menu_outbox',
              'IsPauseMenuShown', 'pause', 'pause_menu_sheet', 'pause_menu_sheet', 'native-pause-menu/', side='any'),
    # 0.6.2: guardar y cargar partida desde el menú de pausa (ventanas hijas, pause_submenu = save / load).
    SheetSpec('pause_save', 'pause_save_sheet', 'aac_ps_', 'AACPS1', 'aac_pause_save_outbox',
              f"And(IsPauseMenuShown, {PAUSE_SUBMENU}'save'))", 'pause', 'pause_save_sheet', 'pause_save_sheet',
              'native-pause-save/', side='any', submenu='save'),
    SheetSpec('pause_load', 'pause_load_sheet', 'aac_pl_', 'AACPL1', 'aac_pause_load_outbox',
              f"And(IsPauseMenuShown, {PAUSE_SUBMENU}'load'))", 'pause', 'pause_load_sheet', 'pause_load_sheet',
              'native-pause-load/', side='any', submenu='load'),
    # 0.6.3: confirmación de salir (ventana creada para cada uso: su apertura es un latido, no pause_submenu). La abre también
    # Alt+F4 desde la partida, sin el menú de pausa: por eso su apertura no exige IsPauseMenuShown.
    SheetSpec('pause_exit', 'pause_exit_sheet', 'aac_px_', 'AACPX1', 'aac_pause_exit_outbox',
              "GetVariableSystem.HasValue('aac_px_open', 'yes')", 'pause', 'pause_exit_sheet',
              'pause_exit_sheet', 'native-pause-exit/', side='any', submenu='exit'),
    # 0.6.24: Configuración (jomini_settings_window) abierta desde el menú de pausa. El propio juego fija pause_submenu = 'settings'
    # al terminar su _show (el menú principal también la abre, pero allí IsPauseMenuShown es falso y sigue nativa).
    SheetSpec('pause_settings', 'pause_settings_sheet', 'aac_cfg_', 'AACST1', 'aac_pause_settings_outbox',
              f"And(IsPauseMenuShown, {PAUSE_SUBMENU}'settings'))", 'pause', 'settings_sheet', 'settings_sheet',
              'native-pause-settings/', side='any', submenu='settings'),
)
REGISTRY = Registry(SHEETS)
# 0.4.4: modo de acantonar de la sonda (station_probe). No se sabe si saca la interfaz del modo
# normal; si lo hiciera, meta_info (emisor único) se ocultaría y la sonda no publicaría nada.
STATION_PROBE_FLAG = 'aac_sp_mode'
STATION_PROBE_MODE = f"GetVariableSystem.HasValue('{STATION_PROBE_FLAG}', 'yes')"
# Ventanas de hoja abiertas fuera del modo normal de la interfaz (SheetSpec.gui_mode).
MODE_WINDOWS = any_of([s.raw for s in SHEETS if s.gui_mode] + [STATION_PROBE_MODE])
PANEL = REGISTRY.panel
PANEL_RAW = PANEL.raw
PANEL_TOP = REGISTRY.panel_top
NATIVE_BLOCKER = REGISTRY.native_blocker
spec = REGISTRY.spec
layer = REGISTRY.layer
opened = REGISTRY.opened
peers = REGISTRY.peers
any_opened = REGISTRY.any_opened
parents = REGISTRY.parents
outboxes = REGISTRY.outboxes

# 0.6.10: (hoja, categoría) con Inicio, Fin y X (restablecer filtros). Con una de ellas visible se ceden los receptores nativos de
# Inicio (go_to_capital) y de X (subir la velocidad): no deben actuar a la vez que la hoja. Una prueba comprueba la lista.
FILTER_VIEWS = (('marriage', 'filters'), ('title_election', 'filters'), ('character', 'court_sort'), ('court', 'courtiers_sort'))


def filter_keys_gate() -> str:
    return any_of([f"And(GetVariableSystem.HasValue('aac_campaign_focus', '{focus}'), "
                   f"GetVariableSystem.HasValue('{spec(focus).prefix}cat', '{category}'))" for focus, category in FILTER_VIEWS])


# Sonda de ventanas (0.3.5, diagnóstico): escribe en debug.log qué clases de ventana
# declara el juego (centro, derecha, izquierda…) y qué hojas están abiertas cuando algo
# cambia. La compañera no la decodifica; se lee en debug.log (AACZ1).
PROBE_OUTBOX = 'aac_window_probe_outbox'
PROBE_VARIABLES = (PROBE_OUTBOX, 'aac_window_probe_now', 'aac_window_probe_sig', 'aac_window_probe_go',
                   'aac_event_diag')


def variables() -> tuple[str, ...]:
    """Variables de todas las hojas, que se limpian al volver al menú principal."""
    return (tuple(name for s in SHEETS for name in s.load().VARIABLES) + PROBE_VARIABLES
            + importlib.import_module('station_probe').VARIABLES)


def manifest_entry(sheet: SheetSpec, contract: dict) -> dict[str, object]:
    """Lo que la compañera necesita para analizar y apilar la hoja sin código propio."""
    return dict(protocol=sheet.protocol, focus=sheet.focus, contract=sheet.manifest, source=sheet.source, layer=sheet.layer,
                categories=contract.get('categories', {}), notices=list(contract.get('notices', [])))
