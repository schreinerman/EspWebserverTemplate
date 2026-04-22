/**
 *******************************************************************************
 ** Created by Manuel Schreiner
 **
 ** Copyright © 2021 io-expert.com. All rights reserved.
 **
 ** 1. Redistributions of source code must retain the above copyright notice,
 **    this condition and the following disclaimer.
 **
 ** This software is provided by the copyright holder and contributors "AS IS"
 ** and any warranties related to this software are DISCLAIMED.
 ** The copyright owner or contributors be NOT LIABLE for any damages caused
 ** by use of this software.

 *******************************************************************************
 */

/**
 *******************************************************************************
 **\file appconfig.c
 **
 ** App Configuration
 ** A detailed description is available at
 ** @link AppConfigGroup file description @endlink
 **
 ** History:
 ** - 2021-2-3  1.00  Manuel Schreiner
 ** - 2026-04-20  1.10  Manuel Schreiner  Added WiFi AP and hostname fields
 *******************************************************************************
 */

#if !defined(__APPCONFIG_H__)
#define __APPCONFIG_H__

/* C binding of definitions if building with C++ compiler */
//#ifdef __cplusplus
//extern "C"
 //{
 //#endif

/**
 *******************************************************************************
 ** \defgroup AppConfigGroup App Configuration
 **
 ** Provided functions of AppConfig:
 **
 **
 *******************************************************************************
 */

//@{

/**
 *******************************************************************************
 ** \page appconfig_module_includes Required includes in main application
 ** \brief Following includes are required
 ** @code
 ** #include "appconfig.h"
 ** @endcode
 **
 *******************************************************************************
 */

/**
 *******************************************************************************
 ** (Global) Include files
 *******************************************************************************
 */

#include "stdint.h"
#include "./wifimcu/webconfig.h"

/**
 *******************************************************************************
 ** Global pre-processor symbols/macros ('#define') 
 *******************************************************************************
 */

#define APP_VERSION "1.0.0"
#define APP_NAME "example-app"

#define INITIAL_SSID_STATION_MODE ""
#define INITIAL_PASSWORD_STATION_MODE ""

#define INITIAL_SSID_AP_MODE "MyWifiMcuConfigAP"
#define INITIAL_PASSWORD_AP_MODE "MyWifiMcuConfigAP"

#define INITIAL_HOSTNAME "my-wifimcu"

#define INITIAL_WWW_NAME "admin"
#define INITIAL_WWW_PASS "admin"


/**
 *******************************************************************************
 ** Global type definitions ('typedef') 
 *******************************************************************************
 */

typedef struct __attribute__((__packed__)) stc_appconfig
{
  char ssidStation[32];
  char passwordStation[32];
  char ssidAp[32];
  char passwordAp[32];
  char hostname[32];
  char wwwUser[32];
  char wwwPass[32];
  
  char MyString32[32];
  char MyString64[64];
  char MyString128[128];
  uint8_t MyUInt8;
  int8_t MyInt8;
  uint16_t MyUInt16;
  int16_t MyInt16;
  uint32_t MyUInt32;
  int32_t MyInt32;

  uint32_t u32magic;
} stc_appconfig_t;

/**
 *******************************************************************************
 ** Global variable declarations ('extern', definition in C source)
 *******************************************************************************
 */

/**
 *******************************************************************************
 ** Global function prototypes ('extern', definition in C source) 
 *******************************************************************************
 */

#if defined(ARDUINO_ARCH_ESP8266)
void AppConfig_Init(ESP8266WebServer* pWebServerHandle);
#else
void AppConfig_Init(WebServer* pWebServerHandle);
#endif
void AppConfig_Write(void);
const char* AppConfig_GetStaSsid(void);
const char* AppConfig_GetStaPassword(void);
void AppConfig_SetStaSsid(const char* ssid);
void AppConfig_SetStaPassword(const char* pass);
const char* AppConfig_GetApSsid(void);
const char* AppConfig_GetApPassword(void);
void AppConfig_SetApSsid(const char* ssid);
void AppConfig_SetApPassword(const char* pass);
const char* AppConfig_GetHostname(void);
void AppConfig_SetHostname(const char* hostname);
const char* AppConfig_GetWwwUser(void);
void AppConfig_SetWwwUser(const char* WwwUser);
const char* AppConfig_GetWwwPass(void);
void AppConfig_SetWwwPass(const char* WwwPass);

const char* AppConfig_GetMyString32(void);
void AppConfig_SetMyString32(const char* MyString32);
const char* AppConfig_GetMyString64(void);
void AppConfig_SetMyString64(const char* MyString64);
const char* AppConfig_GetMyString128(void);
void AppConfig_SetMyString128(const char* MyString128);
uint8_t AppConfig_GetMyUInt8(void);
void AppConfig_SetMyUInt8(uint8_t MyUInt8);
int8_t AppConfig_GetMyInt8(void);
void AppConfig_SetMyInt8(int8_t MyInt8);
uint16_t AppConfig_GetMyUInt16(void);
void AppConfig_SetMyUInt16(uint16_t MyUInt16);
int16_t AppConfig_GetMyInt16(void);
void AppConfig_SetMyInt16(int16_t MyInt16);
uint32_t AppConfig_GetMyUInt32(void);
void AppConfig_SetMyUInt32(uint32_t MyUInt32);
int32_t AppConfig_GetMyInt32(void);
void AppConfig_SetMyInt32(int32_t MyInt32);


//@} // AppConfigGroup

//#ifdef __cplusplus
//}
//#endif

#endif /* __APPCONFIG_H__ */

/**
 *******************************************************************************
 ** EOF (not truncated)
 *******************************************************************************
 */
