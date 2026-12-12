/* SPDX-License-Identifier: GPL-2.0-or-later */
/* Experimental adapter. A successful reference build is not hardware validation. */
#include QMK_KEYBOARD_H
#include "profile.h"
#include "eeconfig.h"
#include "he_lighting_core.h"
#include "he_lighting_qmk.h"

STATIC_ASSERT(EECONFIG_USER_DATA_SIZE == HL_SIZE, "Lighting EEPROM reservation mismatch");
STATIC_ASSERT(RGB_MATRIX_LED_COUNT == HL_LED_COUNT, "Review the ISO LED map for this board");
STATIC_ASSERT(PROFILE_COUNT == 3, "This adapter requires three HE profiles");

static hl_state_t lighting;
static uint8_t last_he = 255;
static uint32_t started;
static const uint8_t effects[HL_EFFECT_COUNT] = {
    RGB_MATRIX_SOLID_COLOR, RGB_MATRIX_BREATHING, RGB_MATRIX_CYCLE_ALL,
    RGB_MATRIX_CYCLE_LEFT_RIGHT, RGB_MATRIX_CYCLE_UP_DOWN,
    RGB_MATRIX_RAINBOW_MOVING_CHEVRON, RGB_MATRIX_SOLID_REACTIVE_SIMPLE,
    RGB_MATRIX_TYPING_HEATMAP, RGB_MATRIX_SOLID_COLOR
};

void hl_qmk_init(void) {
    uint8_t persisted[HL_SIZE];
    if (eeconfig_is_user_datablock_valid()) {
        eeconfig_read_user_datablock(persisted, 0, sizeof(persisted));
        hl_init(&lighting, persisted);
    } else hl_init(&lighting, NULL);
    last_he = 255;
}

void eeconfig_init_user_datablock(void) {
    uint8_t defaults[HL_SIZE];
    hl_defaults(defaults);
    eeconfig_update_user_datablock(defaults, 0, sizeof(defaults));
}

static bool save_config(const uint8_t *data, size_t length, void *context) {
    (void)context;
    return eeconfig_update_user_datablock(data, 0, length) == length;
}

void hl_qmk_receive(uint8_t *data, uint8_t length) {
    hl_protocol(&lighting, data, length, save_config, NULL);
}

void hl_qmk_invalidate(void) { lighting.dirty = true; }

void hl_qmk_task(void) {
    uint8_t current = profile_get_current_index();
    if (!lighting.dirty && current == last_he) return;
    const uint8_t *p = hl_profile(&lighting, current);
    if (!p) return;
    /* Enable first: this Keychron fork ignores setters while RGB is disabled. */
    rgb_matrix_enable_noeeprom();
    rgb_matrix_mode_noeeprom(effects[p[16]]);
    rgb_matrix_sethsv_noeeprom(p[17], p[18], ((uint16_t)p[19] * p[22] + 127) / 255);
    rgb_matrix_set_speed_noeeprom(p[20]);
    if (!p[21]) rgb_matrix_disable_noeeprom();
    started = timer_read32();
    last_he = current;
    lighting.dirty = false;
}

/* Runs inside the RGB engine, before stock lock/wireless/profile indicators.
 * Suspension, RGB disable and idle shutdown keep using the normal QMK path. */
bool hl_qmk_indicators(void) {
    uint8_t current = profile_get_current_index();
    if (current != last_he || rgb_matrix_get_mode() != RGB_MATRIX_SOLID_COLOR) return true;
    uint8_t pixels[HL_LED_COUNT][3];
    if (hl_render(&lighting, current, timer_elapsed32(started), pixels)) {
        for (uint8_t i = 0; i < HL_LED_COUNT; ++i)
            rgb_matrix_set_color(i, pixels[i][0], pixels[i][1], pixels[i][2]);
    }
    return true;
}
