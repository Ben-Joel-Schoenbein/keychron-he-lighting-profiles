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

static uint16_t get16(const uint8_t *p) {
    return (uint16_t)p[0] | ((uint16_t)p[1] << 8);
}

static bool zeroes(const uint8_t *p, size_t count) {
    while (count--) if (*p++) return false;
    return true;
}

/* Reject malformed UTF-8, overlong encodings, surrogates and control bytes. */
static bool valid_name(const uint8_t *p) {
    size_t i = 0;
    bool visible = false;
    while (i < 16 && p[i]) {
        uint32_t cp = p[i++];
        unsigned follow = 0;
        uint32_t minimum = 0;
        if (cp >= 0xc2 && cp <= 0xdf) { follow = 1; cp &= 0x1f; minimum = 0x80; }
        else if (cp >= 0xe0 && cp <= 0xef) { follow = 2; cp &= 0x0f; minimum = 0x800; }
        else if (cp >= 0xf0 && cp <= 0xf4) { follow = 3; cp &= 7; minimum = 0x10000; }
        else if (cp >= 0x80 || cp < 32 || cp == 127) return false;
        while (follow--) {
            if (i >= 16 || (p[i] & 0xc0) != 0x80) return false;
            cp = (cp << 6) | (p[i++] & 0x3f);
        }
        if (cp < minimum || cp > 0x10ffff || (cp >= 0xd800 && cp <= 0xdfff)) return false;
        /* Python str.strip whitespace set. */
        if (!(cp == 32 || cp == 0x85 || cp == 0xa0 || cp == 0x1680 ||
              (cp >= 0x2000 && cp <= 0x200a) || cp == 0x2028 || cp == 0x2029 ||
              cp == 0x202f || cp == 0x205f || cp == 0x3000)) visible = true;
    }
    return i > 0 && i < 16 && visible && zeroes(p+i, 16-i);
}

bool hl_validate(const uint8_t *blob) {
    if (memcmp(blob, "HELP", 4) || blob[4] != HL_SCHEMA || blob[5] < 1 || blob[5] > HL_MAX_PROFILES) return false;
    if (blob[9] > HL_MAX_ANIMATIONS || blob[10] != 1 || blob[11] || get32(blob+12) != checksum(blob)) return false;
    for (uint8_t he = 0; he < 3; ++he) if (blob[6+he] >= blob[5]) return false;
    for (uint8_t i = 0; i < blob[5]; ++i) {
        const uint8_t *p = blob+16+24*i;
        if (!valid_name(p) || p[16] >= HL_EFFECT_COUNT || p[21] > 1) return false;
        if (p[16] == 8 ? p[23] >= blob[9] : p[23] != 0) return false;
        for (uint8_t j = 0; j < i; ++j)
            if (!strcmp((const char *)p, (const char *)blob+16+24*j)) return false;
    }
    if (!zeroes(blob+16+24*blob[5], 24*(HL_MAX_PROFILES-blob[5]))) return false;
    for (uint8_t i = 0; i < blob[9]; ++i) {
        const uint8_t *a = blob+HL_ANIMATIONS_OFFSET+HL_ANIMATION_SIZE*i;
        uint16_t duration = get16(a+16);
        if (!valid_name(a) || duration < 10 || duration > 6000 || a[18] > 1 || a[19] < 1 || a[19] > HL_MAX_ZONES) return false;
        for (uint8_t j = 0; j < i; ++j)
            if (!strcmp((const char *)a, (const char *)blob+HL_ANIMATIONS_OFFSET+HL_ANIMATION_SIZE*j)) return false;
        for (uint8_t j = 0; j < a[19]; ++j) {
            const uint8_t *z = a+20+HL_ZONE_SIZE*j;
            if (zeroes(z, 14) || (z[13] & 0xfe) || z[14] < 1 || z[14] > HL_MAX_FRAMES || z[15]) return false;
            uint16_t previous = 0;
            for (uint8_t k = 0; k < z[14]; ++k) {
                const uint8_t *f = z+16+6*k;
                uint16_t at = get16(f);
                if (at > duration || (k == 0 ? at != 0 : at <= previous) || f[5] > 1) return false;
                previous = at;
            }
            if (!zeroes(z+16+6*z[14], 6*(HL_MAX_FRAMES-z[14]))) return false;
        }
        if (!zeroes(a+20+HL_ZONE_SIZE*a[19], HL_ZONE_SIZE*(HL_MAX_ZONES-a[19]))) return false;
    }
    return zeroes(blob+HL_ANIMATIONS_OFFSET+HL_ANIMATION_SIZE*blob[9], HL_ANIMATION_SIZE*(HL_MAX_ANIMATIONS-blob[9]));
}

void hl_defaults(uint8_t *blob) {
    memset(blob, 0, HL_SIZE);
    memcpy(blob, "HELP", 4);
    blob[4] = HL_SCHEMA;
    blob[5] = 3;
    blob[10] = 1;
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
            r[14] = 255; r[15] = 1; /* project effect IDs 0..8 */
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

/* Called on a validated active configuration only; later zones overwrite earlier ones. */
bool hl_render(const hl_state_t *state, uint8_t he_index, uint32_t elapsed_ms, uint8_t pixels[HL_LED_COUNT][3]) {
    const uint8_t *p = hl_profile(state, he_index);
    if (!p || p[16] != 8 || !p[21]) return false;
    const uint8_t *a = state->blob+HL_ANIMATIONS_OFFSET+HL_ANIMATION_SIZE*p[23];
    uint32_t tick = elapsed_ms/10;
    uint16_t duration = get16(a+16);
    if (a[18]) tick %= duration;
    else if (tick > duration) tick = duration;
    memset(pixels, 0, HL_LED_COUNT*3);
    for (uint8_t j = 0; j < a[19]; ++j) {
        const uint8_t *z = a+20+HL_ZONE_SIZE*j;
        const uint8_t *left = z+16;
        uint8_t rgb[3] = {left[2], left[3], left[4]};
        for (uint8_t k = 1; k < z[14]; ++k) {
            const uint8_t *right = z+16+6*k;
            if (tick < get16(right)) {
                if (!left[5]) {
                    uint32_t distance = get16(right)-get16(left), weight = tick-get16(left);
                    for (uint8_t c = 0; c < 3; ++c)
                        rgb[c] = (left[2+c]*(distance-weight) + right[2+c]*weight + distance/2)/distance;
                }
                break;
            }
            left = right;
            memcpy(rgb, left+2, 3);
        }
        for (uint8_t c = 0; c < 3; ++c) rgb[c] = ((uint16_t)rgb[c]*p[22]+127)/255;
        for (uint8_t key = 0; key < HL_LED_COUNT; ++key)
            if (z[key/8] & (1U << (key%8))) memcpy(pixels[key], rgb, 3);
    }
    return true;
}
