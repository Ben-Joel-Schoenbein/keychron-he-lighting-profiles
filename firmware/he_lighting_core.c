/* SPDX-License-Identifier: GPL-2.0-or-later */
#include "he_lighting_core.h"
#include <string.h>

static uint32_t checksum(const uint8_t *blob) {
    uint32_t crc = UINT32_C(0xffffffff);
    for (size_t i = 0; i < HL_SIZE; ++i) {
        if (i >= 12 && i < 16) continue;
        crc ^= blob[i];
        for (uint8_t bit = 0; bit < 8; ++bit)
            crc = (crc >> 1) ^ ((crc & 1) ? UINT32_C(0xedb88320) : 0);
    }
    return ~crc;
}

static uint32_t get32(const uint8_t *p) {
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) | ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

static void put32(uint8_t *p, uint32_t value) {
    for (uint8_t i = 0; i < 4; ++i) p[i] = (uint8_t)(value >> (i * 8));
}

bool hl_validate(const uint8_t *blob) {
    if (memcmp(blob, "HELP", 4) || blob[4] != HL_SCHEMA || blob[5] < 1 || blob[5] > HL_MAX_PROFILES) return false;
    if (blob[9] || blob[10] || blob[11] || get32(blob + 12) != checksum(blob)) return false;
    for (uint8_t he = 0; he < 3; ++he) if (blob[6 + he] >= blob[5]) return false;
    for (uint8_t i = 0; i < blob[5]; ++i) {
        const uint8_t *p = blob + 16 + 24 * i;
        const uint8_t *end = memchr(p, 0, 16);
        if (!end || end == p || p[16] >= HL_EFFECT_COUNT || p[21] > 1 || p[23]) return false;
        for (const uint8_t *c = p; c < end; ++c) if (*c < 32) return false;
    }
    for (uint8_t i = 0; i < blob[5]; ++i)
        for (uint8_t j = 0; j < i; ++j)
            if (!strcmp((const char *)blob + 16 + 24 * i, (const char *)blob + 16 + 24 * j)) return false;
    return true;
}

void hl_defaults(uint8_t *blob) {
    memset(blob, 0, HL_SIZE);
    memcpy(blob, "HELP", 4);
    blob[4] = HL_SCHEMA;
    blob[5] = 3;
    blob[6] = 0; blob[7] = 1; blob[8] = 2;
    static const char *names[] = {"Office", "Gaming", "Rainbow"};
    static const uint8_t values[][7] = {
        {0, 24, 60, 255, 128, 1, 160},
        {1, 0, 255, 255, 160, 1, 220},
        {3, 0, 255, 255, 90, 1, 180}
    };
    for (uint8_t i = 0; i < 3; ++i) {
        memcpy(blob + 16 + 24 * i, names[i], strlen(names[i]));
        memcpy(blob + 32 + 24 * i, values[i], 7);
    }
    put32(blob + 12, checksum(blob));
}

void hl_init(hl_state_t *state, const uint8_t *persisted) {
    memset(state, 0, sizeof(*state));
    if (persisted && hl_validate(persisted)) memcpy(state->blob, persisted, HL_SIZE);
    else hl_defaults(state->blob);
    state->dirty = true;
}

const uint8_t *hl_profile(const hl_state_t *state, uint8_t he_index) {
    if (he_index >= 3) return NULL;
    return state->blob + 16 + 24 * state->blob[6 + he_index];
}

void hl_protocol(hl_state_t *state, uint8_t *r, size_t length, hl_save_fn save, void *context) {
    if (length != 32 || r[0] != HL_GROUP) return;
    r[30] = 0;
    size_t offset = (size_t)r[3] | ((size_t)r[4] << 8);
    size_t count = r[5];
    switch (r[1]) {
        case 0: /* INFO */
            memset(r + 6, 0, 24);
            memcpy(r + 6, "HELP", 4);
            r[10] = HL_SCHEMA;
            r[11] = HL_SIZE & 255;
            r[12] = HL_SIZE >> 8;
            r[13] = HL_MAX_PROFILES;
            r[14] = 255; /* project effect IDs 0..7 */
            break;
        case 1: /* READ */
        case 3: /* WRITE */
            if (count < 1 || count > 24 || offset >= HL_SIZE || count > HL_SIZE-offset) { r[30] = 2; break; }
            if (r[1] == 1) memcpy(r + 6, state->blob + offset, count);
            else {
                if (!state->transaction) { r[30] = 3; break; }
                memcpy(state->staging + offset, r + 6, count);
                for (size_t i = offset; i < offset + count; ++i) state->received[i / 8] |= (uint8_t)(1U << (i % 8));
            }
            break;
        case 2: /* BEGIN */
            memset(state->staging, 0, HL_SIZE);
            memset(state->received, 0, sizeof(state->received));
            state->transaction = true;
            break;
        case 4: /* APPLY: atomic RAM update after a complete, validated transfer */
            if (!state->transaction) { r[30] = 3; break; }
            for (size_t i = 0; i < HL_SIZE; ++i) {
                if (!(state->received[i / 8] & (1U << (i % 8)))) { r[30] = 3; return; }
            }
            if (!hl_validate(state->staging)) { r[30] = 4; break; }
            memcpy(state->blob, state->staging, HL_SIZE);
            state->transaction = false;
            state->dirty = true;
            break;
        case 5: /* SAVE: explicit persistence only */
            if (!save || !save(state->blob, HL_SIZE, context)) r[30] = 5;
            break;
        default:
            r[30] = 1;
            break;
    }
}
