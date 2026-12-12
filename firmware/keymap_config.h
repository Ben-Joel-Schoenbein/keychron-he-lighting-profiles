/* SPDX-License-Identifier: GPL-2.0-or-later */
#pragma once
#if defined(EECONFIG_USER_DATA_SIZE) && EECONFIG_USER_DATA_SIZE != 1120
#error "Existing user EEPROM reservation needs manual integration"
#endif
#define EECONFIG_USER_DATA_SIZE 1120
#define EECONFIG_USER_DATA_VERSION 0x484c0002
