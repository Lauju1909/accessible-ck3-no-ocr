"""Nombrar personajes en un evento (0.5.17): nombre del hijo (nacimiento) y nombre del papa.

Los widgets nativos (event_window_widget_name_child / name_pope, controlador name_character)
traen un campo de texto y botones de sugerencia. Aquí cada widget publica filas propias en el
recorrido del evento, entre la descripción y las opciones:

    nm/0/<id>   el nombre: Intro lo edita (campo nativo con foco), Intro lo aplica y Escape
                restaura el original (SetCurrentName).
    nm/<k>/<id> sugerencias (familiares, antepasado, fe, cultura): Intro la elige.

Los widgets no se ven desde la raíz del evento: cada uno se apunta al crearse en una lista
enlazada de variables (aac_nm_prev/next/first/tail, selladas con la generación) y la raíz
solo consulta su primer y último elemento. La edición es una máquina de estados de un único
emisor: los eventos del campo (Intro, perder foco, Escape) solo dejan una bandera
(aac_nm_fin) y el ciclo del widget la resuelve.
"""
from __future__ import annotations

from dataclasses import dataclass

from shortcut_diagnostics import get, join, set_value

WIDGETS = ('gui/event_window_widgets/event_window_widget_name_child.gui',
           'gui/event_window_widgets/event_window_widget_name_pope.gui')

EDIT = 'aac_nm_edit'
NOT_EDITING = f"EqualTo_string({get(EDIT)}, '')"
GENERATION = get('aac_generation')
ID = 'UIntToString(Character.GetID)'
CONTROLLER = 'EventWindowWidgetNameCharacter'
NAME = f'{CONTROLLER}.GetCurrentName'

# Protagonistas del evento (retratos), en el orden en que se ven. Solo los que el juego
# muestra con su información (ShouldShowPortraitInfo): los demás son anónimos a propósito.
PERSON_SLOTS = ('left_portrait', 'right_portrait', 'lower_left_portrait', 'lower_center_portrait', 'lower_right_portrait')


def person_avail(index: int) -> str:
    slot = PERSON_SLOTS[index]
    return f"And(EventWindowData.HasPortraitCharacter('{slot}'), EventWindowData.ShouldShowPortraitInfo('{slot}'))"


def _first_person() -> str:
    acc = "''"
    for index in reversed(range(len(PERSON_SLOTS))):
        acc = f"Select_CString({person_avail(index)}, 'char/{index}', {acc})"
    return acc


def _last_person() -> str:
    acc = "''"
    for index in range(len(PERSON_SLOTS)):
        acc = f"Select_CString({person_avail(index)}, 'char/{index}', {acc})"
    return acc


# 0.7.7: Intro sobre un protagonista abre su ficha (F1) con el clic nativo del retrato. Mientras se
# consulta, el evento no recupera el foco; al cerrarse F1 lo recupera en la misma fila.
INSPECT = 'aac_event_inspect'
INSPECTING = f"GetVariableSystem.HasValue('{INSPECT}', 'yes')"
INSPECT_FP = 'aac_event_inspect_fp'
INSPECT_CURSOR = 'aac_event_inspect_cursor'

FIRST_PERSON = _first_person()
LAST_PERSON = _last_person()
# Lo que hay antes de las filas de widgets / opciones: el último personaje o la descripción.
BEFORE_WIDGETS = f"Select_CString(EqualTo_string({LAST_PERSON}, ''), 'description', {LAST_PERSON})"

# Raíz del evento: ¿hay widgets de nombre en este evento? Primer y último elemento.
HAS = (f"And(EqualTo_string({get('aac_nm_first_gen')}, {GENERATION}), "
       f"Not(EqualTo_string({get('aac_nm_first')}, '')))")
BEFORE_OPTIONS = (f"Select_CString({HAS}, GetVariableSystem.Get(Concatenate('aac_nm_last/', {get('aac_nm_tail')})), "
                  f"{BEFORE_WIDGETS})")


def key(prefix: str, ident: str = ID) -> str:
    return f"Concatenate('{prefix}/', {ident})"


def vget(k: str) -> str:
    return f'GetVariableSystem.Get({k})'


def vset(k: str, value: str) -> str:
    return f'GetVariableSystem.Set({k}, {value})'


def vset_if(k: str, value: str, condition: str) -> str:
    return vset(k, f'Select_CString({condition}, {value}, {vget(k)})')


def stmt(expression: str, event: str = 'on_finish') -> str:
    return f'{event} = "[{expression}]"'


def eq(a: str, b: str) -> str:
    return f'EqualTo_string({a}, {b})'


def q(text: str) -> str:
    return "'" + text + "'"


def flag(name: str, value: str = 'yes') -> str:
    return f"GetVariableSystem.HasValue('{name}', '{value}')"


@dataclass(frozen=True)
class Row:
    slot: int
    avail: str          # bool
    label: str          # CString evaluable solo si está disponible (o ya capturada)
    action: str         # expresión de onclick
    capture: str = ''   # si no, expresión que se captura en una variable antes de leerla


def cursor(slot: int) -> str:
    return f"Concatenate('nm/{slot}/', {ID})"


def child_rows() -> tuple[Row, ...]:
    female = 'Character.IsFemale'
    family = 'Culture.ShouldSuggestFamilyName'

    def parent(male: str, fem: str, valid: str, what: str, base: str) -> tuple[str, str, str]:
        both = f"Select_CString({female}, '{what[1]}', '{what[0]}')"
        return (f'And({family}, Or(And({female}, {fem}.IsValid), And(Not({female}), {male}.IsValid)))',
                join([f"'Como su '", both, "', '", f"Localize(Select_CString({female}, {fem}.GetFirstNameBase, {male}.GetFirstNameBase))"]),
                f"{CONTROLLER}.SetCurrentNameCultural(Select_CString({female}, {fem}.GetFirstNameBase, {male}.GetFirstNameBase))")
    # (hombre, mujer): padre/madre, abuelo/abuela paternos y maternos, como en el widget nativo.
    specs = (('Character.GetFather', 'Character.GetMother', ('padre', 'madre')),
             ('Character.GetFather.GetFather', 'Character.GetFather.GetMother', ('abuelo paterno', 'abuela paterna')),
             ('Character.GetMother.GetFather', 'Character.GetMother.GetMother', ('abuelo materno', 'abuela materna')))
    rows = []
    for index, (male, fem, what) in enumerate(specs, start=1):
        avail, label, action = parent(male, fem, '', what, '')
        rows.append(Row(index, avail, label, action, capture=label))
    rows.append(Row(4, 'Culture.ShouldSuggestAncestorName', "'Un antepasado al azar'",
                    f'{CONTROLLER}.SetCurrentNameCultural({CONTROLLER}.GetRandomAvailableAncestorName)'))
    rows.append(Row(5, f'Character.GetFaith.HasReservedNames({female})',
                    "Concatenate('Un nombre al azar de la fe ', Character.GetFaith.GetAdjectiveNoTooltip)",
                    f'{CONTROLLER}.SetCurrentNameCultural({CONTROLLER}.GetRandomAvailableFaithName)'))
    rows.append(Row(6, "'(bool)yes'", "Concatenate('Un nombre al azar de la cultura ', Character.GetCulture.GetNameNoTooltip)",
                    f'{CONTROLLER}.SetCurrentName({CONTROLLER}.GetRandomAvailableCultureName)'))
    return tuple(rows)


def pope_rows() -> tuple[Row, ...]:
    return (Row(1, 'Character.GetPrimaryTitle.HasHoldingRegnalNames(Character.IsFemale)',
                "'Un nombre regio adecuado al azar'",
                f'{CONTROLLER}.SetCurrentName({CONTROLLER}.GetRandomAvailableRegnalName)'),
            Row(2, "'(bool)yes'", "Concatenate('Un nombre al azar de la cultura ', Character.GetCulture.GetNameNoTooltip)",
                f'{CONTROLLER}.SetCurrentName({CONTROLLER}.GetRandomAvailableCultureName)'))


def label_for(pope: bool) -> str:
    if pope:
        return "'Nombre del papa'"
    pos = vget(key('aac_nm_pos'))
    number = (f"Select_CString({eq(pos, q('0'))}, '1', Select_CString({eq(pos, q('1'))}, '2', "
              f"Select_CString({eq(pos, q('2'))}, '3', '4')))")
    several = f"Or(Not({eq(pos, q('0'))}), Not({eq(vget(key('aac_nm_next')), q(''))}))"
    return join(["Select_CString(Character.IsFemale, 'Niña', 'Niño')", f"Select_CString({several}, Concatenate(' ', {number}), '')"])


def adapt(source: str, relative: str, session: str) -> str:
    from gui_source import apply_edits, parse
    pope = relative.endswith('name_pope.gui')
    rows = pope_rows() if pope else child_rows()
    root = parse(source).children[0]
    first = next(b for b in root.children if b.kind == 'editbox_standard')
    editing = eq(get(EDIT), ID)
    controller = CONTROLLER
    fin_apply = vset(q('aac_nm_fin'), q('apply'))
    fin_lost = vset(q('aac_nm_fin'), f"Select_CString(And({editing}, {eq(get('aac_nm_fin'), q(''))}), 'apply', {get('aac_nm_fin')})")
    field = f'''editbox_standard = {{
        size = {{ 240 30 }}
        visible = "[{editing}]"
        blockoverride "editbox_properties" {{
            name = "aac_nm_edit_field"
            text = "[{NAME}]"
            focus_on_visible = yes
            ontextedited = "[{controller}.OnEditCurrentName]"
            onreturnpressed = "[{fin_apply}]"
            oneditingfinished = "[{fin_lost}]"
        }}
    }}'''
    edits = [(first.closing, first.closing, f'\nvisible = "[Not({editing})]"\n'),
             (first.closing + 1, first.closing + 1, '\n' + field),
             (root.closing, root.closing, '\n' + widgets(rows, pope, session))]
    return apply_edits(source, edits)


def widgets(rows: tuple[Row, ...], pope: bool, session: str) -> str:
    import event_accessibility as ea
    owned = (f"And(Not(IsPauseMenuShown), And({ea.EVENT_FOCUS}, "
             f"And(Not(EventWindowData.IsShowingTransition), {eq(get('aac_event_fingerprint'), ea.FINGERPRINT)})))")
    registered = eq(vget(key('aac_nm_reg')), GENERATION)
    live = f'And({owned}, {registered})'
    prev = vget(key('aac_nm_prev'))
    nxt = vget(key('aac_nm_next'))
    pos = vget(key('aac_nm_pos'))
    empty = "''"
    do = flag('aac_nm_do')
    editing = eq(get(EDIT), ID)

    # --- Registro en la lista enlazada (una vez por generación) -----------------------------
    previous = f"Select_CString({eq(get('aac_nm_tail_gen'), GENERATION)}, {get('aac_nm_tail')}, '')"
    position = (f"Select_CString({eq(prev, empty)}, '0', Select_CString({eq(vget(f'Concatenate(\'aac_nm_pos/\', {prev})'), chr(39)+'0'+chr(39))}, '1', "
                f"Select_CString({eq(vget(f'Concatenate(\'aac_nm_pos/\', {prev})'), chr(39)+'1'+chr(39))}, '2', '3')))")
    link = f"Concatenate('aac_nm_next/', {prev})"
    register = '\n'.join((
        stmt(vset("'aac_nm_do'", f"Select_CString(And({owned}, Not({registered})), 'yes', '')")),
        stmt(vset_if(key('aac_nm_prev'), previous, do)),
        stmt(vset_if(key('aac_nm_next'), empty, do)),
        stmt(vset_if(key('aac_nm_pos'), position, do)),
        stmt(vset(link, f"Select_CString(And({do}, Not({eq(prev, empty)})), {ID}, {vget(link)})")),
        stmt(vset_if("'aac_nm_first'", ID, f'And({do}, {eq(prev, empty)})')),
        stmt(vset_if("'aac_nm_first_gen'", GENERATION, f'And({do}, {eq(prev, empty)})')),
        stmt(vset_if("'aac_nm_tail'", ID, do)),
        stmt(vset_if("'aac_nm_tail_gen'", GENERATION, do)),
        stmt(vset_if(key('aac_nm_reg'), GENERATION, do)),
    ))

    # --- Navegación -----------------------------------------------------------------------
    slots = [0] + [r.slot for r in rows]
    avail = {0: "'(bool)yes'", **{r.slot: r.avail for r in rows}}

    def at(slot: int) -> str:
        return ea.focus(cursor(slot))

    exit_up = f"Select_CString({eq(prev, empty)}, {BEFORE_WIDGETS}, {vget(f'Concatenate(\'aac_nm_last/\', {prev})')})"

    def exit_down(slot: int) -> str:
        return (f"Select_CString({eq(nxt, empty)}, Select_CString(GreaterThan_int32({ea.COUNT}, '(int32)0'), 'option/0', {cursor(slot)}), "
                f"Concatenate('nm/0/', {nxt}))")

    def down_target(slot: int) -> str:
        acc = exit_down(slot)
        for later in reversed([s for s in slots if s > slot]):
            acc = f'Select_CString({avail[later]}, {cursor(later)}, {acc})'
        return acc

    def up_target(slot: int) -> str:
        acc = exit_up
        for earlier in [s for s in slots if s < slot]:
            acc = f'Select_CString({avail[earlier]}, {cursor(earlier)}, {acc})'
        return acc

    last_row = cursor(0)
    for r in rows:
        last_row = f'Select_CString({r.avail}, {cursor(r.slot)}, {last_row})'
    keys = ''
    for slot in slots:
        gate = f'And({live}, And({at(slot)}, {avail[slot]}))'
        keys += ea.navigate(f'nm_up_{slot}', '_up', gate, up_target(slot))
        keys += ea.navigate(f'nm_down_{slot}', '_down', gate, down_target(slot))

    # --- Edición ---------------------------------------------------------------------------
    start_gate = f'And({live}, And({at(0)}, {ea.PLAIN}))'
    begin = f'''button = {{ name = aac_event_nm_begin size = {{ 1 1 }} alpha = 0
        shortcut = confirm shortcut = confirm_2 enabled = "[{start_gate}]"
        {stmt(vset("'aac_nm_go'", f"Select_CString({start_gate}, 'yes', '')"), 'onclick')}
        {stmt(vset_if("'aac_nm_orig'", NAME, flag('aac_nm_go')), 'onclick')}
        {stmt(vset_if(key('aac_nm_status'), "''", flag('aac_nm_go')), 'onclick')}
        {stmt(vset_if("'aac_nm_fin'", "''", flag('aac_nm_go')), 'onclick')}
        {stmt(vset_if("'aac_event_sig'", "''", flag('aac_nm_go')), 'onclick')}
        {stmt(vset_if(f"'{EDIT}'", ID, flag('aac_nm_go')), 'onclick')} }}
        button = {{ name = aac_event_nm_cancel size = {{ 1 1 }} alpha = 0
        shortcut = close_window enabled = "[And({live}, {editing})]"
        {stmt(vset_if("'aac_nm_fin'", "'cancel'", f'And({live}, {editing})'), 'onclick')} }}'''
    dispatch = (f"Select_CString(And({editing}, {eq(get('aac_nm_fin'), q('cancel'))}), 'aac_nm_cancel', "
                f"Select_CString(And({editing}, Not({eq(get('aac_nm_fin'), empty)})), 'aac_nm_apply', 'aac_nm_noop'))")
    finish = ''.join(f'''
        state = {{ name = aac_nm_{verb} duration = 0.001
            {stmt(vset(key('aac_nm_status'), f"'{verb}'"), 'on_start')}
            {stmt(vset("'aac_nm_fin'", "''"), 'on_start')}
            {stmt(vset(f"'{EDIT}'", "''"), 'on_start')}
            {stmt(vset("'aac_event_sig'", "''"), 'on_start')}
            {stmt(f'{CONTROLLER}.SetCurrentName({get("aac_nm_orig")})', 'on_start') if verb == 'cancel' else ''} }}''' for verb in ('cancel', 'apply'))
    finish += "\n        state = { name = aac_nm_noop duration = 0.001 on_start = \"[NOP]\" }"
    # Etiquetas de familiares: se capturan solo cuando existen (un familiar inexistente no se evalúa).
    capture_states = ''
    capture_dispatch = ''
    for r in rows:
        if r.capture:
            capture_states += f'''
        state = {{ name = aac_nm_label_{r.slot} duration = 0.001 {stmt(vset(key(f'aac_nm_label{r.slot}'), r.capture), 'on_start')} }}'''
            capture_dispatch += f"\n        {stmt(f'PdxGuiWidget.TriggerAnimation(Select_CString({r.avail}, {chr(39)}aac_nm_label_{r.slot}{chr(39)}, {chr(39)}aac_nm_noop{chr(39)}))')}"

    def label(r: Row) -> str:
        return vget(key(f'aac_nm_label{r.slot}')) if r.capture else r.label

    maintenance = '\n'.join((
        stmt(vset(key('aac_nm_last'), last_row)),
        stmt(f'PdxGuiWidget.TriggerAnimation({dispatch})'),
        ))
    housekeeping = f'''widget = {{ name = aac_event_nm_state size = {{ 1 1 }} alwaystransparent = yes
        {ea.tick('aac_event_nm_register', register)}
        {finish}{capture_states}
        {ea.tick('aac_event_nm_work', maintenance + capture_dispatch, duration='0.05')}
    }}'''

    # --- Publicación de filas --------------------------------------------------------------
    def wire_row(kind: str, slot: int, name: str, description: str, expanded: str) -> str:
        condition = f'And({live}, And({at(slot)}, {avail[slot]}))'
        index = join([pos, f"'{slot}'"])
        body = ea.publish(session, 'nm', kind, name, description, "'(bool)yes'", condition,
                          expanded=expanded, preview="'(bool)no'", surface_expr=get('aac_event_surface'), index_text=index)
        return body.replace(f'aac_event_publish_nm_{kind}', f'aac_event_publish_nm_{slot}', 1)

    text = join([vget(key('aac_nm_status')), "';'", NAME])
    published = wire_row('name', 0, label_for(pope), text, editing)
    for r in rows:
        published += wire_row('suggest', r.slot, label(r), NAME, "'(bool)no'")

    activations = ''
    for r in rows:
        gate = f'And({live}, And({at(r.slot)}, And({r.avail}, {ea.PLAIN})))'
        activations += f'''button = {{ name = aac_event_nm_choose_{r.slot} size = {{ 1 1 }} alpha = 0
            shortcut = confirm shortcut = confirm_2 enabled = "[{gate}]"
            onclick = "[{r.action}]"
            {stmt(vset("'aac_event_sig'", "''"), 'onclick')} }}'''
    return f'''widget = {{ name = aac_event_nm_reader size = {{ 1 1 }} alwaystransparent = yes
        {keys} {begin} {activations} {housekeeping} {published}
    }}'''


def persons(session: str, surface: str, live: str) -> str:
    """Filas de los protagonistas: nombre, relación con el jugador y opinión, como en los retratos.

    El texto de cada retrato se captura en una variable solo si el retrato existe (un
    personaje ausente no se evalúa); la fila publica esa variable.
    """
    import event_accessibility as ea
    from gui_expr import signed
    count = ea.COUNT
    rows = ''
    states = ''
    dispatch = []
    for index, slot in enumerate(PERSON_SLOTS):
        pc = f"EventWindowData.GetPortraitCharacter('{slot}')"
        alive = f'{pc}.IsAlive'
        local = f'{pc}.IsLocalPlayer'
        related = f'And({alive}, And(Or({pc}.HasRelationTo(GetPlayer), Not({pc}.IsIndependentRuler)), Not({local})))'
        foreign = f'And({pc}.HasLandedTitles, And(Not({pc}.HasRelationTo(GetPlayer)), {pc}.IsIndependentRuler))'
        opinion = signed(f'{pc}.GetOpinionOf(GetPlayer)')
        hidden = f"EventWindowData.ShouldHideImprisonment('{slot}')"
        text = join([f'{pc}.GetShortUINameNoTooltip',
                     f"Select_CString({related}, Concatenate(', ', {pc}.GetRelationToStringShort(GetPlayer)), '')",
                     f"Select_CString({foreign}, Concatenate(', ', {pc}.GetPrimaryTitle.GetNameNoTierNoTooltip), '')",
                     f"Select_CString(And({pc}.IsValid, And({alive}, Not({local}))), Concatenate(', opinión ', {opinion}), '')",
                     f"Select_CString({alive}, '', ', muerto')",
                     f"Select_CString(And({pc}.IsImprisoned, Not({hidden})), ', encarcelado', '')"])
        variable = f'aac_event_person_{index}'
        states += f"\n        state = {{ name = aac_event_person_{index} duration = 0.001 {set_value(variable, text, 'on_start')} }}"
        pick = f"Select_CString({person_avail(index)}, 'aac_event_person_{index}', 'aac_event_person_noop')"
        dispatch.append(f'on_finish = "[PdxGuiWidget.TriggerAnimation({pick})]"')
        cursor = f"'char/{index}'"
        here = f'And({live}, {ea.focus(cursor)})'
        down = (f"Select_CString({HAS}, Concatenate('nm/0/', {get('aac_nm_first')}), "
                f"Select_CString(GreaterThan_int32({count}, '(int32)0'), 'option/0', {cursor}))")
        for later in reversed(range(index + 1, len(PERSON_SLOTS))):
            down = f"Select_CString({person_avail(later)}, 'char/{later}', {down})"
        up = "'description'"
        for earlier in range(index):
            up = f"Select_CString({person_avail(earlier)}, 'char/{earlier}', {up})"
        rows += ea.navigate(f'person_up_{index}', '_up', here, up) + ea.navigate(f'person_down_{index}', '_down', here, down)
        # 0.7.7: Intro abre la ficha del protagonista (clic nativo del retrato, portrait_base). El personaje solo
        # se lee en el onclick, que no se evalúa sin el retrato (person_avail en enabled).
        gate = f'And({here}, And({ea.PLAIN}, {person_avail(index)}))'
        rows += f'''button = {{ name = aac_event_person_open_{index} size = {{ 1 1 }} alpha = 0
            shortcut = confirm shortcut = confirm_2 enabled = "[{gate}]"
            {set_value(INSPECT_CURSOR, cursor, 'onclick')}
            {set_value(INSPECT_FP, ea.FINGERPRINT, 'onclick')}
            {set_value(INSPECT, "'yes'", 'onclick')}
            {set_value('aac_event_sig', "''", 'onclick')}
            onclick = "[DefaultOnCharacterClick({pc}.GetID)]" }}'''
        published = ea.publish(session, surface, 'person', get(variable), "''", "'(bool)yes'", here, f"'(int32){index}'",
                               expanded="'(bool)no'", preview="'(bool)no'")
        rows += published.replace(f'aac_event_publish_{surface}_person', f'aac_event_publish_{surface}_person_{index}', 1)
    capture = ea.tick('aac_event_person_capture', '\n'.join(dispatch))
    state = (f'widget = {{ name = aac_event_person_state size = {{ 1 1 }} alwaystransparent = yes\n'
             f'        state = {{ name = aac_event_person_noop duration = 0.001 on_start = "[NOP]" }}{states}\n'
             f'        {capture}\n    }}')
    return state + rows
