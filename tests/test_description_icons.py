"""Cobertura de iconos contra localización real de todas las fechas del contrato."""
from pathlib import Path
import json
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'companion')]
from build_mod import GAME
from gui_source import parse
from collection_model import DESCRIPTION_ICONS, _clean_description
from control_model import parse_control


class DescriptionIconTests(unittest.TestCase):
    def test_adjacent_icon_labels_are_spoken_once_without_joining_words(self):
        cases = (
            ('Administración: @skill_stewardship_icon!#P +2#!', 'Administración: +2'),
            ('@skill_martial_icon! Marcial: #P +2#!', 'Marcial: +2'),
            ('Opinión de todo refinado\x16courtly_icon!: -10', 'Opinión de todo refinado: -10'),
            ('refinado@courtly_icon!+2', 'refinado +2'),
            ('Efecto@courtly_icon!: -10', 'Efecto Refinado: -10'),
            ('Refinado\n\n@courtly_icon! +2', 'Refinado\n\nRefinado. +2'),
            ('Refinado\n@courtly_icon! +2', 'Refinado\n Refinado. +2'),
            ('superrefinado@courtly_icon! +2', 'superrefinado Refinado. +2'),
            ('@courtly_icon! refinados', 'Refinado. refinados'),
            # Rasgo Tímido en la sesión c0c3fed3 (0.2.5): rechazado por icono desconocido.
            ('Resistencia a la peste: @epidemic_icon!#P +5#!', 'Resistencia a la peste: +5'),
        )
        for raw, expected in cases:
            with self.subTest(raw=raw):
                self.assertEqual(_clean_description(raw), expected)

    def test_event_option_tooltip_with_style_s_and_static_modifier(self):
        # Evento «Favorito impopular» (0.6.9, 2026-10-24): rechazado por \x15S y STATIC_MODIFIER.
        raw = ('\x15F Aunque me duele…\x15!\n\n\x15S Sucederá\n'
               '\x15!\x15indent_newline:3 • Ganas \x15V; \x15TOOLTIP:STATIC_MODIFIER,placated_vassals_modifier '
               '\x15P \x15L; Vasallos aplacados\x15!\x15!\x15!\x15! durante \x15V; 5 años\x15!\x15!')
        cleaned = _clean_description(raw)
        self.assertNotIn('\x15', cleaned)
        self.assertIn('Sucederá', cleaned)
        self.assertIn('Vasallos aplacados', cleaned)
        self.assertIn('durante 5 años', cleaned)
        # Rasgo con propietario en el efecto de la segunda opción.
        trait = _clean_description('\x15TOOLTIP:GAME_TRAIT,humble,32980 \x15L; Humilde\x15!\x15!')
        self.assertEqual(trait, 'Humilde')

    def test_any_game_text_format_after_u0015_is_removed(self):
        # Duelo (0.6.23, sesión 45aa58b1): \x15BOL rechazaba cada opción con «caracteres de control».
        raw = ('\x15indent_newline:0 \x15!\x15indent_newline:3 • \x15BOL Ataque inseguro:\x15! intentas atacar, '
               'miserablemente\x15!\x15indent_newline:0 \n\x15color_light_red Herida\x15! \x15aptitude_good Buena\x15!')
        cleaned = _clean_description(raw)
        self.assertNotIn('\x15', cleaned)
        self.assertIn('• Ataque inseguro: intentas atacar, miserablemente', cleaned)
        self.assertIn('Herida Buena', cleaned)
        # Duelo (sesión 2fc5d921): formatos encadenados y el icono de pérdida de realización espiritual.
        wounded = _clean_description('Has recibido el \x15E; \x15TOOLTIP:GAME_CONCEPT,trait rasgo\x15!\x15! \x15L;V; '
                                     '\x15TOOLTIP:GAME_TRAIT,wounded_1,15160 \x15L; Herido\x15!\x15!\x15!\x15!')
        self.assertEqual(wounded, 'Has recibido el rasgo Herido')
        loss = _clean_description('Pierdes \x15negative_value 12\x15! de \x15E; \x15TOOLTIP:GAME_CONCEPT,spiritual_fulfillment '
                                  'realización espiritual\x15!\x15!\xa0\x16spiritual_fulfillment_loss_icon! \x15weak (Los actos)\x15!')
        self.assertNotIn('\x16', loss)
        self.assertIn('Pierdes 12 de realización espiritual', loss)
        # Evento de corte «Un sitio en la corte» (sesión 65b4fee5): enlace a un puesto de la corte.
        position = _clean_description('• Nombrarás a \x15ONCLICK:CHARACTER,15411 \x15TOOLTIP:CHARACTER,15411 \x15L \x15high Gran cacique\x15! '
                                      '\x15high Áed\x15!\x15!\x15!\x15! tu \x15TOOLTIP:COURT_POSITION_TYPE,royal_architect_court_position '
                                      '\x15L; Arquitecto real\x15!\x15!\x15!')
        self.assertEqual(position, '• Nombrarás a Gran cacique Áed tu Arquitecto real')
        # Misma opción, más abajo (sesión 91a14fd2): icono de aptitud con parámetros.
        aptitude = _clean_description('• Su \x15E; \x15TOOLTIP:GAME_CONCEPT,aptitude aptitud\x15!\x15! es '
                                      '\x15aptitude_average \x16aptitude:3:inherit_color!media\x15!\x15!')
        self.assertEqual(aptitude, '• Su aptitud es media')
        # «Una conjura en la corte» (0.7.2, run 258d1d40): el enlace a la conjura dejaba la opción sin leer y la compañera,
        # que no deja elegir a ciegas, bloqueaba Intro. Cualquier enlace a un objeto con id numérico válido se retira.
        scheme = _clean_description('\x15indent_newline:0 \x15!\x15indent_newline:3 • Se destapa la existencia de la \x15E; '
                                    '\x15TOOLTIP:GAME_CONCEPT,scheme conjura\x15!\x15! \x15EMP \x15L; \x15TOOLTIP:SCHEME,16777772 '
                                    '\x15TOOLTIP:SCHEME,16777772 Asesinato\x15! Cacique Cathalán\x15!\x15!\x15!\x15!')
        self.assertEqual(scheme, '• Se destapa la existencia de la conjura Asesinato Cacique Cathalán')
        self.assertEqual(_clean_description('\x15ONCLICK:ARTIFACT,42 \x15TOOLTIP:ARTIFACT,42 Corona\x15!'), 'Corona')
        # «Malos augurios de Oriel» (0.7.6.1, sesión ea6554ef): enlace a una epidemia en la descripción del evento.
        epidemic = _clean_description('La última vez que pregunté, el brote de \x15ONCLICK:EPIDEMIC,3 \x15TOOLTIP:EPIDEMIC,3 '
                                      '\x15L; gripe del humor frío\x15!\x15!\x15! estaba bajo control…')
        self.assertEqual(epidemic, 'La última vez que pregunté, el brote de gripe del humor frío estaba bajo control…')
        # Misma sesión (af1283c7): la opción 2 traía stress_critical_icon, desconocido; el icono de estrés seguido de «de
        # estrés» se omite, porque el texto ya lo nombra («Pierdes 8 Ganancia de estrés. de estrés» en la opción 1).
        critical = _clean_description('• Ganas \x15negative_value 20\x15!\xa0\x15TOOLTIP:GAME_CONCEPT,stress_critical_i '
                                      '\x16stress_critical_icon!\x15! de \x15E; \x15TOOLTIP:GAME_CONCEPT,stress Estrés\x15!\x15! '
                                      '(crítico) porque eres \x15TOOLTIP:GAME_TRAIT,generous,13199 \x15L; Generoso\x15!\x15!\x15!')
        self.assertEqual(critical, '• Ganas 20  de Estrés (crítico) porque eres Generoso')
        gain = _clean_description('• Pierdes \x15positive_value 8\x15!\xa0\x15TOOLTIP:GAME_CONCEPT,stress_gain_i '
                                  '\x16stress_gain_icon!\x15! de \x15E; \x15TOOLTIP:GAME_CONCEPT,stress estrés\x15!\x15! porque eres Generoso')
        self.assertEqual(gain, '• Pierdes 8  de estrés porque eres Generoso')
        self.assertEqual(_clean_description('+10 \x16stress_gain_icon!'), '+10 Ganancia de estrés.')
        # Carta de un dogma adoptado (0.7.8.1, sesión bf8e3ebc): la consecuencia de «Que así sea» traía fervor_icon y
        # divergence_icon, el rito principal con id 0 y la fe con su clave; la opción no se leía.
        dogma = _clean_description(
            '\x15indent_newline:0 \x15!\x15indent_newline:3 • El \x15E; \x15TOOLTIP:GAME_CONCEPT,rite rito\x15!\x15! del \x15E; '
            '\x15ONCLICK:RITE,1 \x15TOOLTIP:RITE,1 \x15L; insularismo\x15!\x15!\x15!\x15! se ha desviado más del \x15E; '
            '\x15TOOLTIP:GAME_CONCEPT,mainline_rite rito principal\x15!\x15! del \x15E; \x15ONCLICK:RITE,0 \x15TOOLTIP:RITE,0 '
            '\x15L; rito romano\x15!\x15!\x15!\x15!, lo que provoca que el \x15E; \x15TOOLTIP:GAME_CONCEPT,fervor fervor\x15!\x15!\xa0'
            '\x15TOOLTIP:GAME_CONCEPT,fervor_i \x16fervor_icon!\x15! anual disminuya más rápido\x15!\x15indent_newline:0 \n'
            '\x15!\x15indent_newline:3 • La \x15E; \x15TOOLTIP:GAME_CONCEPT,rite_divergence divergencia\x15!\x15! aumenta en '
            '\x15negative_value 5\x15!\xa0\x15TOOLTIP:GAME_CONCEPT,divergence_i \x16divergence_icon!\x15!\x15!\x15indent_newline:0 \n'
            '\x15!\x15indent_newline:3 • El \x15E; \x15TOOLTIP:GAME_CONCEPT,fervor fervor\x15!\x15! \x15V; \x15ONCLICK:FAITH,12 '
            '\x15TOOLTIP:FAITH,christian_faith \x15L; calcedonio\x15!\x15!\x15!\x15! disminuye en \x15negative_value 5.0\x15!\xa0'
            '\x15TOOLTIP:GAME_CONCEPT,fervor_i \x16fervor_icon!\x15!\x15!')
        self.assertEqual(dogma.split('\n'), [
            '• El rito del insularismo se ha desviado más del rito principal del rito romano, lo que provoca que el fervor\xa0 anual '
            'disminuya más rápido', '• La divergencia aumenta en 5\xa0 Divergencia. ', '• El fervor calcedonio disminuye en 5.0\xa0 Fervor.'])
        for invalid in ('\x15TOOLTIP:RITE,-1 rito', '\x15ONCLICK:FAITH,x-1 fe', '\x15TOOLTIP:CHARACTER,0 Harold'):
            with self.assertRaises(ValueError):
                _clean_description(invalid)
        for invalid in ('\x15TOOLTIP:SCHEME,0 Asesinato', '\x15TOOLTIP:SCHEME,x Asesinato'):
            with self.assertRaises(ValueError):
                _clean_description(invalid)
        # El texto normal con almohadilla no se toca.
        self.assertEqual(_clean_description('Lema #unidos'), 'Lema #unidos')

    def test_real_related_tooltips_keep_names_ages_culture_and_rite(self):
        evidence = json.loads((ROOT / 'docs/evidencia/relacionados-bd376690-0.1.27.json').read_text(encoding='utf-8-sig'))
        payload = evidence['rejected_frame']
        sid, window, gen, rev, identity, section, role = payload.split('|')[:7]
        contract = {identity: dict(window=window, section=section, role=role, actions=[], source='observed')}
        control = parse_control(payload.encode(), sid, contract)
        for text in ('Harald la Piedra de Esmerilado (hijo)', 'Knud (hijo)',
                     'Años: 25', 'Años: 23', 'Cultura: danesa', 'Rito: Rito romano'):
            self.assertIn(text, control.value)
        self.assertNotIn('\x15', control.value)
        with self.assertRaises(ValueError):
            _clean_description('\x15unknown; Texto')

    def test_observed_difficulty_and_government_frames_decode(self):
        evidence=json.loads((ROOT/'docs/evidencia/ficha-7208a992-0.1.25.json').read_text(encoding='utf-8'))
        for field,payload in evidence['rejected_frames'].items():
            sid,window,gen,rev,identity,section,role=payload.split('|')[:7]
            contract={identity:dict(window=window,section=section,role=role,actions=[],source='observed')}
            control=parse_control(payload.encode(),sid,contract)
            self.assertIn('Media' if field=='difficulty' else 'Feudal',control.value)
        with self.assertRaises(ValueError):
            _clean_description('\x15unknown_style Texto')
        for style,text in (('easy','Fácil'),('medium','Media'),('hard','Avanzada')):
            self.assertEqual(_clean_description(f'\x15difficulty_{style} {text}\x15!'),text)

    def test_all_icons_keep_semantic_text_in_source_and_engine_forms(self):
        for icon, meaning in DESCRIPTION_ICONS.items():
            for prefix in ('@', '\x16'):
                with self.subTest(icon=icon, prefix=prefix):
                    self.assertEqual(_clean_description(f'{prefix}{icon}!\n\nRelato completo.'),
                                     meaning + '.\n\nRelato completo.')
        with self.assertRaisesRegex(ValueError, 'unknown_icon'):
            _clean_description('\x16unknown_icon!')

    def test_all_dates_localization_references_have_supported_icons(self):
        definitions = parse((GAME / 'game/common/bookmarks/bookmarks/00_bookmarks.txt')
                            .read_text(encoding='utf-8-sig'))
        scenarios = [b for b in definitions.children if b.kind.startswith('bm_')]
        self.assertEqual(len(scenarios), 22)   # CK3 1.21: mercaderes de 1066 y 1178
        self.assertEqual({b.get('group') for b in scenarios},
                         {'bm_group_867', 'bm_group_1066', 'bm_group_1178'})
        roots = {b.kind + '_desc' for b in scenarios}
        roots.update(b.get('name') + '_desc' for b in definitions.descendants()
                     if b.kind == 'character' and b.get('name'))
        # Comparar también el idioma base evita ocultar iconos por traducciones.
        for language in ('english', 'spanish'):
            loc = {}
            for path in (GAME / 'game/localization' / language).rglob('*.yml'):
                for line in path.read_text(encoding='utf-8-sig').splitlines():
                    match = re.match(r'\s*([\w.]+):\d*\s*"(.*)"\s*$', line)
                    if match:
                        loc[match[1]] = match[2]
            for scenario in scenarios:
                self.assertIn(scenario.kind + '_desc', loc)
            pending = list(roots & loc.keys())
            seen = set()
            icons = set()
            while pending:
                key = pending.pop()
                if key in seen:
                    continue
                seen.add(key)
                value = loc[key]
                icons.update(re.findall(r'@([A-Za-z0-9_]+)!', value))
                references = re.findall(r'\$([\w.]+)(?:\|[^$]*)?\$', value)
                references += ['game_concept_' + key for key in
                               re.findall(r'\[([A-Za-z0-9_]+)(?:\|[^\]]*)?\]', value)]
                pending.extend(key for key in references if key in loc and key not in seen)
            self.assertTrue(icons)
            self.assertFalse(icons - DESCRIPTION_ICONS.keys(), (language, icons))
            self.assertIn('legends_of_ck_icon', icons)
            self.assertIn('story_content_icon', icons)
            self.assertTrue({f'{name}_lifestyle_icon' for name in
                             ('diplomacy', 'learning', 'intrigue', 'stewardship', 'martial')} <= icons)


if __name__ == '__main__':
    unittest.main()
