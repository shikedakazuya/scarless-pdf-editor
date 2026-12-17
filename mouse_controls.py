# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Kazuya Ikeda
"""Exact modifier bindings. Primary is Ctrl on Windows, Command on macOS (Qt)."""
MODIFIERS=('none','ctrl','shift','alt','ctrl+shift','ctrl+alt','shift+alt','ctrl+shift+alt')
DEFAULTS={'move_added':'ctrl','move_object':'ctrl','edit_unit':'ctrl','move_unit':'shift','move_partial':'ctrl+shift','pan':'middle:none','zoom':'ctrl','horizontal':'shift','signature_pan':'middle:none','signature_rotate':'left:ctrl'}

def options(key):
    if key in ('pan','signature_pan','signature_rotate'):return tuple('middle:'+m for m in MODIFIERS)+tuple('left:'+m for m in MODIFIERS if m!='none')
    return tuple(m for m in MODIFIERS if m!='none')

def binding(settings,key):
    default=DEFAULTS[key]
    if key=='move_added':default=settings.value('preferences/move_modifier',default)
    value=settings.value('mouse/'+key,default)
    return value if value in options(key) else DEFAULTS[key]

def conflicts(values):
    # Object and added-text actions can share native-edit bindings: hit tests
    # on added objects run first. The three native actions are ambiguous on
    # the same character, and pan intercepts the entire pointer stream.
    groups=(('edit_unit','move_unit','move_partial'),('zoom','horizontal'))
    for group in groups:
        for i,k in enumerate(group):
            for j in group[i+1:]:
                if values[k]==values[j]:return k,j
    if values['pan'].startswith('left:'):
        m=values['pan'].split(':')[1]
        for k in ('move_added','move_object','edit_unit','move_unit','move_partial'):
            if values[k]==m:return 'pan',k
    if values.get('signature_pan',DEFAULTS['signature_pan'])==values.get('signature_rotate',DEFAULTS['signature_rotate']):return 'signature_pan','signature_rotate'
    return None

def native_action(mod,values,hit,inside):
    if mod==values['move_partial']:return 'move_partial' if hit and inside else 'select'
    if mod==values['move_unit']:return 'move_unit' if hit else 'select'
    if mod==values['edit_unit']:return 'edit_unit' if hit else 'blank_check'
    return 'select'
