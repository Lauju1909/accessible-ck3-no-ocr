"""Pestes (tecla P, Ctrl+3 en Situaciones; window_epidemics.gui) con el motor de hojas (0.7.4).

Pedido del jugador (6 de noviembre de 2026, una captura de la vista): la ventana en el orden de la
imagen, con el texto de la pantalla y de sus tooltips. Decisiones del jugador: cada peste es una
fila con su cabecera y debajo una fila por cada línea de su ficha; se leen la lista y el detalle
que abre la lupa; el tooltip del modo de mapa de pestes queda para más adelante.

Una sola categoría («Pestes»), porque el juego muestra la lista o el detalle, nunca los dos:

- Lista (sin peste enfocada): «Pestes del señorío», «Pestes cercanas» y «Pestes mundiales», que
  Intro pliega y despliega con las variables del propio juego (expand_epidemics_*; el _show de la
  ventana las despliega todas). Plegada, la cabecera lo dice; vacía, el texto del juego («No hay
  pestes en tu señorío»). Cada peste: «nombre, enfermedad, intensidad» (Mayús+V: el tooltip del
  icono, el rasgo de la enfermedad) y debajo, como filas fijas (RowAction), el lugar y la fecha del
  brote, los fallecidos, «Modificadores afectados:» y un icono por fila: el rasgo, los
  modificadores del señorío y los de baronía y condado, con su tooltip en Mayús+V (los niveles de
  infección son un modelo: list_text los recorre solo para la fila enfocada). Intro sobre la peste
  es la lupa («Ver peste»): mueve la cámara y abre el detalle.
- Detalle (EpidemicsWindow.HasFocusedEpidemic): «Ir a la enfermedad» y «Volver a Pestes» (los
  botones de la cabecera; Retroceso y B vuelven también, atajos nativos), el encabezado de zona, la
  misma ficha y las secciones «Infecciones del dominio» (baronías), «Infecciones de señorío» e
  «Infecciones mundiales» (señoríos desplegables con sus baronías). Intro sobre una baronía abre
  su vista y mueve la cámara, como su escudo.

Al pasar de la lista al detalle y al volver, el cursor salta y se lee (jumps). Apertura por
latido: el juego no consulta IsGameViewOpen('epidemics') y la ventana no tiene _hide.
"""
from __future__ import annotations

from pathlib import Path

import campaign_sheets
import list_text
import main_tab_sheet
from gui_expr import chain, num, size, tick, whole
from gui_source import apply_edits, parse
from sheet_engine import Act, Category, NestedRows, RowAction, Rows, Scalar, Sheet, sheet_options
from shortcut_diagnostics import get, join, set_value

SPEC = campaign_sheets.spec('epidemics')
SOURCE = 'game/gui/window_epidemics.gui'
ROOT = 'epidemics_window'
NOTICES = ('', 'open', 'category', 'native', 'nativekey')
W = 'EpidemicsWindow'
FOCUSED = f'{W}.HasFocusedEpidemic'
LISTING = f'Not({FOCUSED})'
F = f'{W}.GetFocusedEpidemic'
E = 'Epidemic'
TYPE = f'{E}.GetType'
TRAIT = f'{TYPE}.GetTrait'
LEVEL = 'EpidemicInfectionLevel'
LEVELS = f'{TYPE}.GetInfectionLevels'
# Sin hijos del modelo: las líneas de la ficha son filas fijas (window_character.gui usa recuentos que pueden ser cero).
NO_CHILDREN = "GetNullCharacterDataModel('(int32)0')"


def text(literal: str) -> str:
    return f"'{literal}'"


def loc(key: str) -> str:
    return f"Localize('{key}')"


def percent(value: str) -> str:
    """«|%/^»: los umbrales del juego son 10, 50, 80 (common/epidemics) y las barras van de 0 a 100: sin multiplicar."""
    return join([whole(value), text('%')])


def exists(var: str) -> str:
    return f"GetVariableSystem.Exists('{var}')"


# --- ficha de una peste (epidemic_item_vbox), en el contexto Epidemic ---
TRAIT_NAME = f'{TRAIT}.GetNameNoTooltipWithDefault(GetNullCharacter.Self)'
# Run 1778463e: con el personaje vacío y su fe (GetNullCharacter.GetFaith, como el tooltip nativo) Mayús+V no publicó nada; el
# nombre sí se leyó. La descripción se pide con el jugador y su rito, el patrón de los demás tooltips de rasgo.
TRAIT_TOOLTIP = join([TRAIT_NAME, text('. '), f'{TRAIT}.GetFullDescription(GetPlayer.Self, GetPlayer.GetRite.Self)'])
HEADER = join([f'{E}.GetNameNoTooltip', text(', '), f'{TYPE}.GetName', text(', '), f'{E}.GetIntensityName'])
WHERE = join([text('El brote comenzó el '), f'{E}.GetStartingOutbreakProvince.GetNameNoTooltip'])
WHEN = join([text('El '), f'{E}.GetOutbreakStartDate.GetString'])
DEATHS = join([loc('game_concept_fatalities'), text(': '), num(f'{E}.GetTotalCharacterDeaths')])
DEATHS_DETAIL = join([loc('game_concept_fatalities'), text('. '), loc('game_concept_fatalities_desc')])
HAS_REALM = f'{TYPE}.HasRealmModifiers'
HAS_LOCAL = f'Or({TYPE}.HasProvinceModifiers, {TYPE}.HasCountyModifiers)'

# Tooltips de los modificadores (epidemic_modifier_tooltip): título, peste, concepto, explicación y, por cada nivel
# de infección con ese modificador, «Por encima del N%» y su efecto. Los niveles se acumulan con list_text.
REALM_READER = 'aac_ep_lvr'
LOCAL_READER = 'aac_ep_lvl'
THRESHOLD = join([text('Por encima del '), percent(f'{LEVEL}.GetThreshold'), text(': ')])
REALM_COLUMNS = (list_text.Column('levels', join([THRESHOLD, f'{LEVEL}.GetRealmModifierDesc']), "'. '"),)
LOCAL_COLUMNS = (list_text.Column('levels', join([
    THRESHOLD,
    f"Select_CString({LEVEL}.HasProvinceModifier, Concatenate(Concatenate({loc('PROVINCE_MODIFIERS')}, ': '), "
    f"{LEVEL}.GetProvinceModifierDesc), '')",
    f"Select_CString(And({LEVEL}.HasProvinceModifier, {LEVEL}.HasCountyModifier), '. ', '')",
    f"Select_CString({LEVEL}.HasCountyModifier, Concatenate(Concatenate({loc('COUNTY_MODIFIERS')}, ': '), "
    f"{LEVEL}.GetCountyModifierDesc), '')"]), "'. '"),)
REALM_HEADING = loc('EPIDEMIC_MODIFIER_HEADING_REALM')
LOCAL_HEADING = loc('PROVINCE_AND_COUNTY_MODIFIERS')


def owner(where: str) -> str:
    """Identidad de la lista de niveles: la fila enfocada y la peste (dos pestes del mismo tipo comparten niveles)."""
    return join([where, text('|'), f'{E}.GetNameNoTooltip'])


def modifiers_tooltip(heading: str, reader: str, where: str) -> str:
    levels = list_text.value(reader, owner(where), 'levels', "'Sin efectos'", "'No se pudieron leer los niveles'")
    return join([heading, text('. '), f'{E}.GetNameNoTooltip', text(', '), loc('game_concept_epidemic'), text('. '),
                 loc('EPIDEMIC_INFECTION_LEVEL_EXPLANATION'), text(' '), levels])


def readers(gate_realm: str, gate_local: str, where: str) -> str:
    """Los dos lectores de niveles, cada uno solo mientras su fila está enfocada."""
    return (list_text.reader(REALM_READER, LEVELS, owner(where), gate_realm, REALM_COLUMNS, include=f'{LEVEL}.HasRealmModifier') +
            list_text.reader(LOCAL_READER, LEVELS, owner(where), gate_local, LOCAL_COLUMNS,
                             include=f'Or({LEVEL}.HasProvinceModifier, {LEVEL}.HasCountyModifier)'))


# --- lista: tres secciones plegables (epidemics_in_my_realm, epidemics_nearby, epidemics_rest_of_world) ---
# (clave, título, variable de plegado, modelo, texto vacío, selección de la lupa)
SECTIONS = (
    ('realm', 'EPIDEMICS_IN_OWN_REALM', 'expand_epidemics_realm', f'{W}.GetOwnRealmEpidemics', 'EPIDEMICS_IN_OWN_REALM_EMPTY',
     'SelectFocusedEpidemicInOwnRealm'),
    ('nearby', 'EPIDEMICS_NEARBY', 'expand_epidemics_nearby', f'{W}.GetNearbyEpidemics', 'EPIDEMICS_NEARBY_EMPTY',
     'SelectFocusedEpidemicNearby'),
    ('world', 'EPIDEMICS_REST_OF_WORLD', 'expand_epidemics_world', f'{W}.GetOtherEpidemics', 'EPIDEMICS_REST_OF_WORLD_EMPTY',
     'SelectFocusedEpidemicInOther'),
)


def fold(key: str, title: str, var: str, available: str) -> Scalar:
    """Cabecera plegable (button_expandable_toggle_field): Intro alterna la variable nativa y dice el nuevo estado."""
    return Scalar(f'{key}_head', join([loc(title), f"Select_CString({exists(var)}, '', ', plegado')"]), available,
                  action=Act(f"GetVariableSystem.Toggle('{var}')", said=f"Select_CString({exists(var)}, 'Plegado', 'Desplegado')"))


def card(key: str, model: str, var: str, select: str) -> NestedRows:
    lines = (
        RowAction('where', WHERE),
        RowAction('when', WHEN),
        RowAction('deaths', DEATHS, detail=DEATHS_DETAIL),
        RowAction('modifiers', loc('AFFECTING_MODIFIERS_LABEL')),
        RowAction('trait', TRAIT_NAME, detail=TRAIT_TOOLTIP),
        RowAction('realm_mods', REALM_HEADING, visible=HAS_REALM, detail=modifiers_tooltip(REALM_HEADING, REALM_READER, text(key)),
                  lazy=True),
        RowAction('local_mods', LOCAL_HEADING, visible=HAS_LOCAL, detail=modifiers_tooltip(LOCAL_HEADING, LOCAL_READER, text(key)),
                  lazy=True),
    )
    names = [line.key for line in lines]

    def unfolded(sheet: Sheet) -> str:
        def on(line: str) -> str:
            mark = f"Concatenate('{key}/', Concatenate({get(sheet.v(key + '_g'))}, '/a{names.index(line)}'))"
            return f"And({sheet.live}, EqualTo_string({sheet.g('cursor')}, {mark}))"
        return readers(on('realm_mods'), on('local_mods'), text(key))

    # La lupa (select_epidemic_button): su tipo mueve la cámara y la fila elige la peste enfocada por su índice.
    # Run 1778463e: al abrir el detalle solo se oía su encabezado («Pestes cercanas»), igual que la sección de la lista: se
    # anuncia antes el tooltip de la lupa con el nombre de la peste.
    view = Act(f'{E}.ZoomCameraTo', then=(f'{W}.{select}(PdxGuiWidget.GetIndexInDataModel)',),
               said=join([loc('OPEN_EPIDEMIC_DETAIL'), text(': '), f'{E}.GetNameNoTooltip']))
    return NestedRows(key, model, HEADER, NO_CHILDREN, detail=join([TRAIT_TOOLTIP, text('. Intro: '), loc('OPEN_EPIDEMIC_DETAIL')]),
                      visible=f'{E}.IsValidCheck', action=view, numbered=False, actions=lines, lazy=True,
                      available=f"And({LISTING}, {exists(var)})", unfolded=unfolded)


def section(key: str, title: str, var: str, model: str, empty: str, select: str) -> tuple:
    return (fold(key, title, var, LISTING),
            Scalar(f'{key}_empty', loc(empty), f'And({LISTING}, And(IsDataModelEmpty({model}), {exists(var)}))'),
            card(key, model, var, select))


LIST_SEGMENTS = tuple(segment for spec in SECTIONS for segment in section(*spec))

# --- detalle (epidemic_in_focus) ---
FOCUS_CONTEXT = F


# And no cortocircuita: la visibilidad de una línea no puede leer el tipo de la peste enfocada fuera de su contexto (sin peste
# sería un objeto nulo; lección de 0.6). focus_readers copia esos dos datos a variables desde dentro del contexto.
FOCUS_REALM = 'aac_ep_focus_realm'
FOCUS_LOCAL = 'aac_ep_focus_local'


def focused_line(key: str, value: str, detail: str = "''", available: str = FOCUSED, **extra) -> Scalar:
    """Línea de la ficha de la peste enfocada: sus widgets cuelgan del Epidemic enfocado y solo existen con él."""
    return Scalar(f'focus_{key}', value, available, detail, context=FOCUS_CONTEXT, lazy=True, **extra)


GO_TO = Scalar('go_to', loc('EPIDEMIC_GO_TO'), FOCUSED, context=FOCUS_CONTEXT, lazy=True,
               action=Act(f'{E}.ZoomCameraTo', said=join([text('Cámara en '), f'{E}.GetNameNoTooltip'])))
BACK = Scalar('back', loc('EPIDEMIC_BACK_LABEL'), FOCUSED, text('Retroceso o B también vuelven a la lista.'),
              action=Act(f'{W}.ClearFocusedEpidemic', said=loc('EPIDEMIC_BACK_LABEL')))
HEADING = Scalar('heading', f'{W}.GetFocusedAreaHeading', FOCUSED)
FOCUS_CARD = (
    focused_line('header', HEADER, TRAIT_TOOLTIP),
    focused_line('where', WHERE),
    focused_line('when', WHEN),
    focused_line('deaths', DEATHS, DEATHS_DETAIL),
    focused_line('modifiers', loc('AFFECTING_MODIFIERS_LABEL')),
    focused_line('trait', TRAIT_NAME, TRAIT_TOOLTIP),
    focused_line('realm_mods', REALM_HEADING, modifiers_tooltip(REALM_HEADING, REALM_READER, text('focus')),
                 f"And({FOCUSED}, GetVariableSystem.HasValue('{FOCUS_REALM}', 'yes'))"),
    focused_line('local_mods', LOCAL_HEADING, modifiers_tooltip(LOCAL_HEADING, LOCAL_READER, text('focus')),
                 f"And({FOCUSED}, GetVariableSystem.HasValue('{FOCUS_LOCAL}', 'yes'))"),
)

# Baronías infectadas (epidemic_infected_province_item): nombre, capital, barra de infección y su tooltip.
ITEM = 'EpidemicInfectedProvinceItem'
P = 'Province'
BAR = f'{ITEM}.GetInfectionProgress'
PROVINCE_TEXT = join([f'{P}.GetNameNoTooltip', f"Select_CString({P}.IsRealmCapital, Concatenate(', ', {loc('game_concept_realm_capital')}), '')",
                      text(', '), loc('game_concept_infection_rate'), text(' '), percent(f'{BAR}.GetCurrentValue')])
PROVINCE_DETAIL = join([loc('game_concept_infection_rate'), text(' en '), f'{P}.GetNameNoTooltip', text(': '), percent(f'{BAR}.GetCurrentValue'),
                        text('. Índice de infección mañana: '), percent(f'{BAR}.GetNextValue'),
                        text('. Infección máxima: '), percent(f'{BAR}.GetMaxValue'),
                        text('. Resistencia a la peste: '), whole(f'{P}.GetEpidemicResistance'),
                        f"Select_CString({P}.IsRealmCapital, Concatenate('. ', {loc('REALM_CAPITAL_TOOLTIP')}), '')"])
# El escudo de la baronía: abre su vista y mueve la cámara.
OPEN_PROVINCE = Act(f"OpenGameViewData('holding_view', {P}.Self)", then=(f'{P}.ZoomCameraTo',), reread=False)
DOMAIN_MODEL = f'{W}.GetFocusedEpidemicDomainInfections'
DOMAIN_VAR = 'expand_epidemic_domain_infections'
DOMAIN = (
    fold('domain', 'EPIDEMIC_INFECTION_IN_DOMAIN', DOMAIN_VAR, f'And({FOCUSED}, DataModelHasItems({DOMAIN_MODEL}))'),
    Rows('domain', DOMAIN_MODEL, PROVINCE_TEXT, PROVINCE_DETAIL, context=f'{ITEM}.GetProvince', action=OPEN_PROVINCE,
         available=f'And({FOCUSED}, {exists(DOMAIN_VAR)})'),
)

# Señoríos infectados (epidemic_infected_realm_item): título, baronías infectadas y media, desplegables con sus baronías.
REALM_ITEM = 'EpidemicInfectedRealm'
REALM_TEXT = join(['Title.GetNameNoTooltip', text('. '), loc('game_concept_baronies'), text(' infectadas: '),
                   num(size(f'{REALM_ITEM}.GetInfectedProvinces')), text(', '), loc('game_concept_infection_rate'), text(' medio '),
                   percent(f'{REALM_ITEM}.GetAverageInfection')])
REALM_DETAIL = join([loc('game_concept_infection_rate'), text(' medio en '), 'Title.GetNameNoTooltip', text(': '),
                     percent(f'{REALM_ITEM}.GetAverageInfection')])


def realms(key: str, title: str, var: str, model: str) -> tuple:
    return (fold(key, title, var, f'And({FOCUSED}, DataModelHasItems({model}))'),
            NestedRows(key, model, REALM_TEXT, f'{REALM_ITEM}.GetInfectedProvinces', PROVINCE_TEXT, detail=REALM_DETAIL,
                       child_detail=PROVINCE_DETAIL, context=f'{REALM_ITEM}.GetTitle', child_context=f'{ITEM}.GetProvince',
                       expanded=f'{REALM_ITEM}.IsExpanded', toggle=f'{REALM_ITEM}.ToggleExpanded', child_action=OPEN_PROVINCE,
                       available=f'And({FOCUSED}, {exists(var)})'))


FOCUS_SEGMENTS = (GO_TO, BACK, HEADING, *FOCUS_CARD, *DOMAIN,
                  *realms('own_realms', 'EPIDEMIC_INFECTION_IN_OWN_REALM', 'expand_epidemic_realm_infections',
                          f'{W}.AccessFocusedEpidemicOwnRealmInfections'),
                  *realms('other_realms', 'EPIDEMIC_INFECTION_IN_OTHER_REALMS', 'expand_epidemic_other_realm_infections',
                          f'{W}.AccessFocusedEpidemicInfectedRealms'))

CATEGORIES = (Category('epidemics', loc('EPIDEMICS_TITLE'), (*LIST_SEGMENTS, *FOCUS_SEGMENTS), empty=text('Sin pestes.')),)
# Las pestañas (situation_tabs, Ctrl+1…3) son un tipo de window_situation_list.gui: sus controles no están en este archivo
# y no se pueden anunciar desde aquí. Ctrl+1 abre Situaciones, que se anuncia sola; Ctrl+2 abre Leyendas, aún sin lectura.
SHEET = Sheet(
    **sheet_options(SPEC), root=W, root_widget='aac_epidemics_sheet', identity='UIntToString(GetPlayer.GetID)',
    categories=CATEGORIES, tabs=(), fixed_count=1, notices=NOTICES,
    # Lupa → detalle (en su encabezado) y Volver → lista (en la primera sección).
    jumps=((f"Select_CString({FOCUSED}, 'focus', 'list')", chain([(FOCUSED, "'heading'")], "'realm_head'")),))
VARIABLES = (SHEET.variables() + (main_tab_sheet.seen(SHEET),) + list_text.names(REALM_READER, REALM_COLUMNS) +
             list_text.names(LOCAL_READER, LOCAL_COLUMNS) + (FOCUS_REALM, FOCUS_LOCAL))
MARKERS = (f'onclick = "[{W}.Close]"', f'datamodel = "[{W}.GetOwnRealmEpidemics]"', f'datamodel = "[{W}.GetNearbyEpidemics]"',
           f'datamodel = "[{W}.GetOtherEpidemics]"', f'datacontext = "[{W}.GetFocusedEpidemic]"',
           f'onclick = "[{W}.ClearFocusedEpidemic]"', 'onclick = "[Epidemic.ZoomCameraTo]"',
           f'onclick = "[{W}.SelectFocusedEpidemicNearby( PdxGuiWidget.GetIndexInDataModel )]"',
           f'datamodel = "[{DOMAIN_MODEL}]"', f'datamodel = "[{W}.AccessFocusedEpidemicOwnRealmInfections]"',
           f'datamodel = "[{W}.AccessFocusedEpidemicInfectedRealms]"', 'datamodel = "[EpidemicType.GetInfectionLevels]"',
           "onclick = \"[GetVariableSystem.Toggle( 'expand_epidemics_realm' )]\"")


def focus_readers() -> str:
    """Lectores de niveles de la ficha enfocada y sus dos datos de visibilidad: cuelgan del Epidemic enfocado, creados solo con él."""
    live = SHEET.live
    flags = '\n'.join((set_value(FOCUS_REALM, f"Select_CString({HAS_REALM}, 'yes', '')"),
                       set_value(FOCUS_LOCAL, f"Select_CString({HAS_LOCAL}, 'yes', '')")))
    gates = {line: f"And({live}, EqualTo_string({SHEET.g('cursor')}, 'focus_{line}'))" for line in ('realm_mods', 'local_mods')}
    return f'''widget = {{ name = aac_ep_focus_readers size = {{ 1 1 }} alwaystransparent = yes
        visible = "[{FOCUSED}]"
        widget = {{ size = {{ 1 1 }} alwaystransparent = yes datacontext = "[{F}]"
            {tick('aac_ep_focus_flags', flags)}
            {readers(gates['realm_mods'], gates['local_mods'], text('focus'))}
        }}
    }}'''


def adapt_window(source: str, session: str) -> str:
    """Latido, lectores de la ficha enfocada y hoja al final de la raíz (la ventana no tiene _hide)."""
    block = main_tab_sheet.root_block(source, ROOT)
    for marker in MARKERS:
        if marker not in source:
            raise ValueError(f'Estructura nativa de {ROOT} no reconocida: {marker}')
    SHEET.check_shortcuts(parse(source))
    widgets = '\n'.join((main_tab_sheet.beat(SHEET), focus_readers(), SHEET.window_widgets(session)))
    return apply_edits(source, [(block.closing, block.closing, '\n' + widgets)])


def build(game: Path, hud: str, session: str, bindings: dict[str, str]) -> tuple[str, dict[str, str]]:
    return main_tab_sheet.build(SHEET, SOURCE, adapt_window, game, hud, session, bindings, beating=True, fresh=True)


def contract() -> dict[str, object]:
    return main_tab_sheet.contract(SPEC, SHEET, tab_source=None, shortcuts={
        'open': 'Intro (sección: plegar o desplegar; peste: ver peste; Ir a la enfermedad; Volver a Pestes; '
                'baronía: su vista; señorío: desplegar)',
        'back': 'Retroceso o B (nativo, en el detalle: volver a Pestes)',
        'tabs': 'Ctrl+1 (Situaciones) y Ctrl+2 (Leyendas, nativo, sin lectura)'})
