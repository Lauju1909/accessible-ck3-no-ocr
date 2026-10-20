"""Piezas comunes de las ventanas de interacción de personaje (0.3.7).

Casi todas las interacciones (514 de 558) usan la ventana genérica
(character_interaction_confirmation_window) y las propias (matrimonio, declarar
guerra…) repiten sus piezas de interaction_templates.gui sobre el mismo contexto
CharacterInteractionConfirmationWindow: quién y a quién, respuesta, opciones,
coste, efectos y enviar (docs/evaluacion-acciones-2026-10-11.md). Este módulo
devuelve esas piezas como segmentos del motor; cada hoja las ordena.

Decisiones del jugador (12 de octubre de 2026): la respuesta («Aceptará»,
«Rechazará») es un elemento propio justo antes de «Enviar», con el motivo en
Mayús+V; enviar es Ctrl+Intro (el botón nativo cede Intro) y se anuncia en
curso («Enviando: …»), porque el juego aún puede pedir confirmación; las
opciones (usar anzuelo, gran boda…) se alternan con Intro.
"""
from __future__ import annotations

import character_list
from gui_expr import YES, signed, tenths, whole
from sheet_engine import Act, NestedRows, Rows, Scalar
from shortcut_diagnostics import join

W = 'CharacterInteractionConfirmationWindow'
PICKED = f'{W}.HasPickedCharacters'
EFFECTS = f'{W}.GetEffectsDescription'


def name(character: str) -> str:
    return f'{character}.GetUINameNoTooltip'


def optional(condition: str, text: str) -> str:
    return f"Select_CString({condition}, {text}, '')"


def prestige(character: str, value: str) -> str:
    """MARRIAGE_PRESTIGE_DESC_OUR y _THEIR («X consigue: +50 de prestigio»), montados con sus funciones.

    El valor es CFixedPoint con el formato nativo |+0: entero redondeado con signo.
    """
    return join([f"Select_CString({character}.IsLocalPlayer, 'Tú', {character}.GetShortUINameNoTooltip)",
                 f"Select_CString({character}.IsLocalPlayer, ' consigues: ', ' consigue: ')",
                 f"Select_CString(GreaterThan_int32({tenths(value)}, '(int32)4'), '+', '')", whole(value),
                 "' de prestigio'"])


def heading(window: str = W) -> Scalar:
    """«Pedir alianza, a Ragnar». Mayús+V: descripción de la interacción."""
    actor = f'{window}.GetPuppetOrActor'
    recipient = f'{window}.GetRecipient'
    text = join([f'{window}.GetSendName',
                 optional(f'Not({actor}.IsLocalPlayer)', join(["', de '", name(actor)])),
                 # Runs 7cfbfa4b y 3a16f2cf: en el matrimonio, mientras se elige, el destinatario no es válido y
                 # su nombre es solo una marca de formato («…, a.»).
                 optional(f"And(Not({window}.IsActorRecipientSame), {recipient}.IsValid)",
                          join(["', a '", name(recipient)]))])
    detail = (f'Select_CString({window}.HasInteractionDescription, {window}.GetInteractionDescription, '
              f'{window}.GetInteractionTooltip)')
    return Scalar('heading', text, detail=detail)


def chosen() -> tuple[Scalar, ...]:
    """Los personajes elegidos (educar a un niño, casar a dos…) y cambiarlos con Intro."""
    secondary_actor = f'{W}.GetSecondaryActor'
    secondary_recipient = f'{W}.GetSecondaryRecipient'
    change_actor = Act(f'{W}.OnChangeOrRevertActorCharacter', said="'Elige de nuevo.'")
    change_recipient = Act(f'{W}.OnChangeOrRevertRecipientCharacter', said="'Elige de nuevo.'")
    return (
        Scalar('secondary_actor', join([f'{W}.GetActorSecondaryLabel', "': '", name(secondary_actor),
                                        optional(f'Or({W}.CanChangeActorCharacter, {W}.CanRevertActorCharacter)',
                                                 "'. Intro: cambiar'")]),
               f'And({PICKED}, {secondary_actor}.IsValid)', action=change_actor),
        Scalar('secondary_recipient', join([f'{W}.GetRecipientSecondaryLabel', "': '", name(secondary_recipient),
                                            optional(f'Or({W}.CanChangeRecipientCharacter, {W}.CanRevertRecipientCharacter)',
                                                     "'. Intro: cambiar'")]),
               f'And({PICKED}, And({W}.ShouldShowSecondaryRecipient, {secondary_recipient}.IsValid))',
               action=change_recipient),
    )


def candidates(model: str, picked: str = PICKED, extra: str | None = None, more: str | None = None) -> tuple[Scalar, Rows]:
    """Indicación del juego («Elige a quién…») y lista de personajes; Intro elige (como el clic en la fila)."""
    choose = Act("CharacterListItem.OnClick('character')", enabled='CharacterListItem.IsSelectable',
                 reason='CharacterListItem.GetUnselectableReason', said=join(["'Elegido: '", name('Character')]))
    return (Scalar('prompt', f'{W}.GetPrompt', f"And(Not({picked}), Not(EqualTo_string({W}.GetPrompt, '')))"),
            character_list.candidates('candidates', model, extra=extra, more=more, action=choose,
                                      available=f'Not({picked})'))


def targets() -> tuple[Scalar, ...]:
    """Título, artefacto u hombres de armas: se dice el elegido; elegir otro aún no se lee.

    Un elemento por caso: Select_CString no cortocircuita y el nombre de un objeto no
    elegido daría errores de script en cada pulso del productor.
    """
    pending = "'. Elegir otro: lectura pendiente'"
    result = []
    for key, label, uses, has, value in (
            ('title', 'Título', f'{W}.UsesTitleTarget', f'{W}.GetSelectedTitle.IsValid', f'{W}.GetSelectedTitle.GetNameNoTooltip'),
            ('artifact', 'Artefacto', f'{W}.UsesArtifactTarget', f'{W}.HasSelectedArtifact', f'{W}.GetSelectedArtifact.GetName'),
            ('maa', 'Hombres de armas', f'{W}.UsesMaaTarget', f'{W}.HasSelectedMaa', f'{W}.GetSelectedMaa.GetName')):
        result.append(Scalar(f'target_{key}', join([f"'{label}: '", value, pending]), f'And({uses}, {has})'))
        result.append(Scalar(f'target_{key}_none', f"'{label}: ninguno{pending[1:]}", f'And({uses}, Not({has}))'))
    return tuple(result)


def scheme() -> Scalar:
    return Scalar('scheme', "'Detalles de la conjura: lectura pendiente'",
                  f'And({W}.ShouldShowScheme, Not({W}.IsActorRecipientSame))')


# --- efectos ---
def tabs(effects: str = EFFECTS) -> str:
    return f'And({effects}.IsMaybeAnswer, {effects}.HasRejectionEffect)'


def tab_label(effects: str = EFFECTS) -> str:
    return (f"Select_CString({effects}.IsShowingOnAcceptEffects, Localize('INTERACTION_SHOW_ACCEPT_EFFECTS'), "
            f"Select_CString({effects}.IsShowingRecipientDeclineEffect, Localize('INTERACTION_SHOW_DECLINE_EFFECTS'), "
            f"Localize('INTERACTION_SHOW_INTERMEDIARY_DECLINE_EFFECTS')))")


def tab_keys(effects: str = EFFECTS) -> str:
    """Ctrl+1…3 son las pestañas nativas (shortcut tab_1…tab_3 en vbox_character_interaction_effects)."""
    return join(["'Ctrl+1: '", "Localize('INTERACTION_SHOW_ACCEPT_EFFECTS')",
                 optional(f'{effects}.IsIntermediaryVisible',
                          join(["'. Ctrl+2: '", "Localize('INTERACTION_SHOW_INTERMEDIARY_DECLINE_EFFECTS')"])),
                 "'. Ctrl+3: '", "Localize('INTERACTION_SHOW_DECLINE_EFFECTS')"])


TABS = tabs()
TAB_LABEL = tab_label()
TAB_KEYS = tab_keys()


def on(character: str, effect: str) -> str:
    """«Sobre ti: …» o «Sobre Ragnar: …»."""
    return join(["'Sobre '", f"Select_CString({character}.IsLocalPlayer, 'ti', {name(character)})", "': '", effect])


def effects(shown: str = PICKED, effects: str = EFFECTS) -> tuple:
    """Pestaña de efectos (si la hay), efectos sobre cada participante y sobre otros.

    0.3.9: «effects» es la descripción de efectos de la ventana (la de una propuesta recibida
    es CharacterInteractionNotificationWindow.GetEffectsDescription, del mismo tipo).
    """
    displayed = f'{effects}.GetDisplayedEffects'
    main = f'{displayed}.GetMainEffect'
    ready = f'And({shown}, {displayed}.HasAnyEffects)'
    return (
        Scalar('effects_tab', join(["'Efectos: '", tab_label(effects)]), f'And({ready}, {tabs(effects)})',
               detail=tab_keys(effects)),
        Scalar('effects_actor', on(f'{effects}.GetActor', f'{main}.GetActorEffect'), f'And({ready}, {displayed}.HasActorEffects)'),
        Scalar('effects_recipient', on(f'{effects}.GetRecipient', f'{main}.GetRecipientEffect'),
               f'And({ready}, {displayed}.HasRecipientEffects)'),
        Scalar('effects_intermediary', on(f'{effects}.GetIntermediary', f'{main}.GetIntermediaryEffect'),
               f'And({ready}, {displayed}.HasIntermediaryEffects)'),
        # El personaje de cada efecto puede faltar (listas): no se lee su nombre (errores de script).
        Rows('effects_others', f'{main}.GetOtherEffects', 'InteractionOtherEffect.GetEffect', available=ready),
    )


def effects_jump(effects: str = EFFECTS) -> tuple[str, str]:
    """Ctrl+1…3 cambian los efectos mostrados: el cursor va a la pestaña y la lee."""
    return (f"Select_CString({tabs(effects)}, {tab_label(effects)}, '')", "'effects_tab'")


# --- opciones, respuesta, coste y enviar ---
OPTION = 'OptionItem'


def options(shown: str = YES, also: tuple[str, ...] = ()) -> NestedRows:
    """«Usar anzuelo, activada»; Intro la alterna (o elige, si son exclusivas) o dice el motivo.

    0.4.1: «also» son los onclick que la ventana añade a la casilla (declarar guerra:
    ToggleHookCheckbox en el blockoverride checkbox_on_click).
    """
    exclusive = f'{W}.HasExclusiveOptions'
    state = f"Select_CString({OPTION}.HasOption, Select_CString({exclusive}, ', elegida', ', activada'), " \
            f"Select_CString({exclusive}, '', ', desactivada'))"
    toggle = Act(f'{OPTION}.OnClick', then=also,
                 enabled=f'And({OPTION}.IsValid, And({OPTION}.CanBeChanged, Or(Not({exclusive}), Not({OPTION}.HasOption))))',
                 reason=f'{OPTION}.GetTooltip',
                 said=join([f"Select_CString({exclusive}, 'Elegida: ', Select_CString({OPTION}.HasOption, 'Desactivada: ', 'Activada: '))",
                            f'{OPTION}.GetName']))
    return NestedRows('options', f'{W}.GetOptionItems', join([f'{OPTION}.GetName', state]), None,
                      detail=f'{OPTION}.GetTooltip', visible=f'{OPTION}.IsShown', action=toggle, numbered=False,
                      available=shown)


def answer(window: str = W) -> Scalar:
    """«Aceptará, puntuación +12». Mayús+V: el motivo (desglose) y lo que pasa si rechaza."""
    score = (f'And(Not({window}.IsForcedToAccept), And(Not({window}.IsAiMaybe), Not({window}.GetRecipient.IsPlayer)))')
    text = join([f"Select_CString({window}.IsForcedToAccept, Localize('ANSWER_REASON_AUTO_ACCEPT'), {window}.GetAnswer)",
                 optional(score, join(["', puntuación '", signed(f'{window}.GetAnswerScore')]))])
    detail = join([f'{window}.GetAnswerReason',
                   optional(f'{window}.HasOnDeclineSummary', join(["'. '", f'{window}.GetOnDeclineSummary']))])
    return Scalar('answer', text, f'{window}.ShouldShowAnswer', detail=detail)


def cost(window: str = W) -> Scalar:
    return Scalar('cost', join(["Localize('INTERACTION_COST')", "' '", f'{window}.GetCostDescription']), f'{window}.HasCost',
                  detail=f'{window}.GetCostTooltip')


def send(label: str = f'{W}.GetSendName', shown: str = YES, enabled: str = f'{W}.CanSend',
         reason: str = f'{W}.GetCanSendDescription') -> Scalar:
    """«Pedir alianza: Ctrl+Intro» o «… No disponible: motivo».

    0.4.2: «enabled» y «reason» son los del botón nativo (llamar a la guerra e intervenir usan
    CanSendOffer y GetSendOfferTooltip de su propia ventana).
    """
    text = (f"Select_CString({enabled}, {join([label, chr(39) + ': Ctrl+Intro' + chr(39)])}, "
            f"{join([label, chr(39) + '. No disponible: ' + chr(39), reason])})")
    return Scalar('send', text, shown, detail=reason)


def send_act(action: str = f'{W}.Send', label: str = f'{W}.GetSendName', enabled: str = f'{W}.CanSend',
             reason: str = f'{W}.GetCanSendDescription') -> Act:
    """Ctrl+Intro desde cualquier elemento: en curso, porque el juego aún puede pedir confirmar."""
    return Act(action, enabled=enabled, reason=reason, said=join(["'Enviando: '", label]))
