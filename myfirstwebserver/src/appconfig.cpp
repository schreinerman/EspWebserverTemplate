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
 *******************************************************************************
 */

#define __APPCONFIG_C__

/**
 *******************************************************************************
 ** Include files
 *******************************************************************************
 */

#include <Arduino.h>
#include "stdint.h"
#include "appconfig.h"
#include "./wifimcu/webconfig.h"

#if defined(ARDUINO_ARCH_ESP8266)
#include <EEPROM.h>
#elif defined(ARDUINO_ARCH_ESP32)
#include "FS.h"
#include "SPIFFS.h"
#define USE_SPIFFS
#elif defined(ARDUINO_ARCH_RP2040)
  #include <EEPROM.h>
#else
#error Not supported architecture
#endif

/**
 *******************************************************************************
 ** Local pre-processor symbols/macros ('#define') 
 *******************************************************************************
 */

#pragma GCC optimize ("-O3")

#define FORMAT_SPIFFS_IF_FAILED true


/**
 *******************************************************************************
 ** Global variable definitions (declared in header file with 'extern') 
 *******************************************************************************
 */


stc_appconfig_t stcAppConfig = {
  {INITIAL_SSID_STATION_MODE},
  {INITIAL_PASSWORD_STATION_MODE},
  {INITIAL_SSID_AP_MODE},
  {INITIAL_PASSWORD_AP_MODE},
  {INITIAL_HOSTNAME},
  {INITIAL_WWW_NAME},
  {INITIAL_WWW_PASS},
  
  "Hello World", // MyString32
  "Hello World", // MyString64
  "Hello World", // MyString128
  8, // MyUInt8
  -8, // MyInt8
  16, // MyUInt16
  -16, // MyInt16
  32, // MyUInt32
  -32, // MyInt32

  0xCFDFAABBUL
};

stc_webconfig_description_t astcAppConfigDescription[] = {
    {enWebConfigTypeStringLen32,"ssid","Wifi-SSID"},
    {enWebConfigTypeStringLen32,"password","Wifi-PSK"},
    {enWebConfigTypeStringLen32,"wwwuser","WWW-User"},
    {enWebConfigTypeStringLen32,"wwwpass","WWW-Pass"},
    
    {enWebConfigTypeStringLen32, "MyString32", "My string variable (maxlen 32)"},
    {enWebConfigTypeStringLen64, "MyString64", "My string variable (maxlen 64)"},
    {enWebConfigTypeStringLen128, "MyString128", "My string variable (maxlen 128)"},
    {enWebConfigTypeUInt8, "MyUInt8", "My Byte variable"},
    {enWebConfigTypeInt8, "MyInt8", "My integer 8-bit variable"},
    {enWebConfigTypeUInt16, "MyUInt16", "My unsigned integer 16-bit variable"},
    {enWebConfigTypeInt16, "MyInt16", "My integer 16-bit variable"},
    {enWebConfigTypeUInt32, "MyUInt32", "My unsigned integer 32-bit variable"},
    {enWebConfigTypeInt32, "MyInt32", "My integer 32-bit variable"},

};

stc_webconfig_handle_t stcWebConfig = {
  (uint8_t*)&stcAppConfig,
  (uint32_t)sizeof(stcAppConfig),
  (uint32_t)((sizeof(astcAppConfigDescription)/sizeof(astcAppConfigDescription[0]))),
  (stc_webconfig_description_t*)astcAppConfigDescription
};

/**
 *******************************************************************************
 ** Local type definitions ('typedef') 
 *******************************************************************************
 */

/**
 *******************************************************************************
 ** Local variable definitions ('static') 
 *******************************************************************************
 */

static bool bInitDone = false;
static bool bWebServerInitDone = false;
static bool bLockWrite = false;
/**
 *******************************************************************************
 ** Local function prototypes ('static') 
 *******************************************************************************
 */

/**
 *******************************************************************************
 ** Function implementation - global ('extern') and local ('static') 
 *******************************************************************************
 */

static bool InitData()
{
  static bool bInitalized = false;
  if (!bInitalized)
  {
    #if defined(USE_SPIFFS)
      if (SPIFFS.begin(FORMAT_SPIFFS_IF_FAILED))
      {
        bInitalized = true;
      } else
      {
        SPIFFS.format();
        if (SPIFFS.begin(FORMAT_SPIFFS_IF_FAILED))
        {
          bInitalized = true;
        }
      }
    #else
      EEPROM.begin(1024);
      bInitalized = true;
    #endif
  }
  return bInitalized;
}
static void ReadData()
{
  #if defined(USE_SPIFFS)
    if (SPIFFS.exists("/config.bin"))
    {
      File file = SPIFFS.open("/config.bin",FILE_READ);
      file.readBytes((char*)&stcAppConfig,sizeof(stcAppConfig));
      file.close();
    }
  #else
    EEPROM.get(0,stcAppConfig);
  #endif
}

static void WriteData()
{
  #if defined(USE_SPIFFS)
    File file = SPIFFS.open("/config.bin",FILE_WRITE);
    if(file){
      file.write((uint8_t*)&stcAppConfig,sizeof(stcAppConfig));
      file.close();
    }
  #else
    EEPROM.put(0,stcAppConfig);
    EEPROM.commit();
  #endif
}

/*********************************************
 * Init App Configuration
 * 
 * pWebServerHandle Webserver handle
 * 
 ********************************************* 
 */
#if defined(ARDUINO_ARCH_ESP8266)
void AppConfig_Init(ESP8266WebServer* pWebServerHandle)
#else
void AppConfig_Init(WebServer* pWebServerHandle)
#endif
{
  if (bInitDone == false)
  {
    bInitDone = true;
    memset(&stcAppConfig,0,sizeof(stcAppConfig));
    if (!InitData())
    {
      return;
    }
    ReadData();
    if (stcAppConfig.u32magic != 0xCFDFAABB)
    {
      bLockWrite = true;
      memset(&stcAppConfig,0,sizeof(stcAppConfig));
      stcAppConfig.u32magic = 0xCFDFAABB;
      AppConfig_SetStaSsid(INITIAL_SSID_STATION_MODE);
      AppConfig_SetStaPassword(INITIAL_PASSWORD_STATION_MODE);
      AppConfig_SetApSsid(INITIAL_SSID_AP_MODE);
      AppConfig_SetApPassword(INITIAL_PASSWORD_AP_MODE);
      AppConfig_SetHostname(INITIAL_HOSTNAME);
      AppConfig_SetWwwUser(INITIAL_WWW_NAME);
      AppConfig_SetWwwPass(INITIAL_WWW_PASS);
      
      AppConfig_SetMyString32("Hello World");
      AppConfig_SetMyString64("Hello World");
      AppConfig_SetMyString128("Hello World");
      AppConfig_SetMyUInt8(8);
      AppConfig_SetMyInt8(-8);
      AppConfig_SetMyUInt16(16);
      AppConfig_SetMyInt16(-16);
      AppConfig_SetMyUInt32(32);
      AppConfig_SetMyInt32(-32);

      bLockWrite = false;
      AppConfig_Write();
    }
    
  }
  if ((bWebServerInitDone != true) && (pWebServerHandle != NULL))
  {
    bWebServerInitDone = true;
    WebConfig_Init(pWebServerHandle,&stcWebConfig);
  }
}

/*********************************************
 * Write App Configuration
 * 
 ********************************************* 
 */
void AppConfig_Write(void)
{
  if (bLockWrite == false)
  {
    bLockWrite = true;
    Serial.println("Updating App Configuration...");

    WriteData();
    
    bLockWrite = false;
  }
}

/*********************************************
 * Get STA-Mode SSID
 * 
 * \return SSID as string
 ********************************************* 
 */
const char* AppConfig_GetStaSsid(void)
{
  if (bInitDone == false)
  {
    AppConfig_Init(NULL);
  }
  return stcAppConfig.ssidStation;
}


/*********************************************
 * Set STA-Mode SSID
 * 
 * \param ssid SSID
 * 
 ********************************************* 
 */
void AppConfig_SetStaSsid(const char* ssid)
{
  if (bInitDone == false)
  {
    AppConfig_Init(NULL);
  }
  strncpy(stcAppConfig.ssidStation,ssid,32);
  AppConfig_Write();
}

/*********************************************
 * Get STA-Mode Password
 * 
 * \return password as string
 ********************************************* 
 */
const char* AppConfig_GetStaPassword(void)
{
  if (bInitDone == false)
  {
    AppConfig_Init(NULL);
  }
  return stcAppConfig.passwordStation;
}

/*********************************************
 * Set STA-Mode Password
 * 
 * \param pass Password
 * 
 ********************************************* 
 */
void AppConfig_SetStaPassword(const char* pass)
{
  if (bInitDone == false)
  {
    AppConfig_Init(NULL);
  }
  strncpy(stcAppConfig.passwordStation,pass,32);
  AppConfig_Write();
}


/**********************************************
 * Get WwwUser - WWW-User
 * 
 * \return WwwUser
 **********************************************
 */
const char* AppConfig_GetWwwUser(void)
{
  if (bInitDone == false)
  {
    AppConfig_Init(NULL);
  }
  return stcAppConfig.wwwUser;
}

/*********************************************
 * Set WwwUser - WWW-User
 * 
 * \param WwwUser WWW-User
 * 
 ********************************************* 
 */
void AppConfig_SetWwwUser(const char* WwwUser)
{
  if (bInitDone == false)
  {
    AppConfig_Init(NULL);
  }
  strncpy(stcAppConfig.wwwUser,WwwUser,32);
  AppConfig_Write();
}
/**********************************************
 * Get WwwPass - WWW-Pass
 * 
 * \return WwwPass
 **********************************************
 */
const char* AppConfig_GetWwwPass(void)
{
  if (bInitDone == false)
  {
    AppConfig_Init(NULL);
  }
  return stcAppConfig.wwwPass;
}

/*********************************************
 * Set WwwPass - WWW-Pass
 * 
 * \param WwwPass WWW-Pass
 * 
 ********************************************* 
 */
 void AppConfig_SetWwwPass(const char* WwwPass)
 {
   if (bInitDone == false)
   {
     AppConfig_Init(NULL);
   }
   strncpy(stcAppConfig.wwwPass,WwwPass,32);
   AppConfig_Write();
 }

/**********************************************
 * Get ApSsid - Wifi AP SSID
 * 
 * \return ApSsid
 **********************************************
 */
const char* AppConfig_GetApSsid(void)
{
  if (bInitDone == false)
  {
    AppConfig_Init(NULL);
  }
  return stcAppConfig.ssidAp;
}

/*********************************************
 * Set ApSsid - Wifi AP SSID
 * 
 * \param ApSsid AP SSID
 * 
 ********************************************* 
 */
void AppConfig_SetApSsid(const char* ApSsid)
{
  if (bInitDone == false)
  {
    AppConfig_Init(NULL);
  }
  strncpy(stcAppConfig.ssidAp,ApSsid,32);
  AppConfig_Write();
}

/**********************************************
 * Get ApPassword - Wifi AP Password
 * 
 * \return ApPassword
 **********************************************
 */
const char* AppConfig_GetApPassword(void)
{
  if (bInitDone == false)
  {
    AppConfig_Init(NULL);
  }
  return stcAppConfig.passwordAp;
}

/*********************************************
 * Set ApPassword - Wifi AP Password
 * 
 * \param ApPassword AP Password
 * 
 ********************************************* 
 */
void AppConfig_SetApPassword(const char* ApPassword)
{
  if (bInitDone == false)
  {
    AppConfig_Init(NULL);
  }
  strncpy(stcAppConfig.passwordAp,ApPassword,32);
  AppConfig_Write();
}

/**********************************************
 * Get Hostname - Hostname
 * 
 * \return Hostname
 **********************************************
 */
const char* AppConfig_GetHostname(void)
{
  if (bInitDone == false)
  {
    AppConfig_Init(NULL);
  }
  return stcAppConfig.hostname;
}

/*********************************************
 * Set Hostname - Hostname
 * 
 * \param Hostname Hostname
 * 
 ********************************************* 
 */
void AppConfig_SetHostname(const char* Hostname)
{
  if (bInitDone == false)
  {
    AppConfig_Init(NULL);
  }
  strncpy(stcAppConfig.hostname,Hostname,32);
  AppConfig_Write();
}


/**********************************************
 * Get MyString32 - My string variable (maxlen 32)
 * 
 * \return MyString32
 **********************************************
 */
const char* AppConfig_GetMyString32(void)
{
  if (bInitDone == false)
  {
    AppConfig_Init(NULL);
  }
  return stcAppConfig.MyString32;
}

/*********************************************
 * Set MyString32 - My string variable (maxlen 32)
 * 
 * \param MyString32 My string variable (maxlen 32)
 * 
 ********************************************* 
 */
void AppConfig_SetMyString32(const char* MyString32)
{
  if (bInitDone == false)
  {
    AppConfig_Init(NULL);
  }
  strncpy(stcAppConfig.MyString32, MyString32, 32);
  AppConfig_Write();
}
/**********************************************
 * Get MyString64 - My string variable (maxlen 64)
 * 
 * \return MyString64
 **********************************************
 */
const char* AppConfig_GetMyString64(void)
{
  if (bInitDone == false)
  {
    AppConfig_Init(NULL);
  }
  return stcAppConfig.MyString64;
}

/*********************************************
 * Set MyString64 - My string variable (maxlen 64)
 * 
 * \param MyString64 My string variable (maxlen 64)
 * 
 ********************************************* 
 */
void AppConfig_SetMyString64(const char* MyString64)
{
  if (bInitDone == false)
  {
    AppConfig_Init(NULL);
  }
  strncpy(stcAppConfig.MyString64, MyString64, 64);
  AppConfig_Write();
}
/**********************************************
 * Get MyString128 - My string variable (maxlen 128)
 * 
 * \return MyString128
 **********************************************
 */
const char* AppConfig_GetMyString128(void)
{
  if (bInitDone == false)
  {
    AppConfig_Init(NULL);
  }
  return stcAppConfig.MyString128;
}

/*********************************************
 * Set MyString128 - My string variable (maxlen 128)
 * 
 * \param MyString128 My string variable (maxlen 128)
 * 
 ********************************************* 
 */
void AppConfig_SetMyString128(const char* MyString128)
{
  if (bInitDone == false)
  {
    AppConfig_Init(NULL);
  }
  strncpy(stcAppConfig.MyString128, MyString128, 128);
  AppConfig_Write();
}
/**********************************************
 * Get MyUInt8 - My Byte variable
 * 
 * \return MyUInt8
 **********************************************
 */
uint8_t AppConfig_GetMyUInt8(void)
{
  if (bInitDone == false)
  {
    AppConfig_Init(NULL);
  }
  return stcAppConfig.MyUInt8;
}

/*********************************************
 * Set MyUInt8 - My Byte variable
 * 
 * \param MyUInt8 My Byte variable
 * 
 ********************************************* 
 */
void AppConfig_SetMyUInt8(uint8_t MyUInt8)
{
  if (bInitDone == false)
  {
    AppConfig_Init(NULL);
  }
  stcAppConfig.MyUInt8 = MyUInt8;
  AppConfig_Write();
}
/**********************************************
 * Get MyInt8 - My integer 8-bit variable
 * 
 * \return MyInt8
 **********************************************
 */
int8_t AppConfig_GetMyInt8(void)
{
  if (bInitDone == false)
  {
    AppConfig_Init(NULL);
  }
  return stcAppConfig.MyInt8;
}

/*********************************************
 * Set MyInt8 - My integer 8-bit variable
 * 
 * \param MyInt8 My integer 8-bit variable
 * 
 ********************************************* 
 */
void AppConfig_SetMyInt8(int8_t MyInt8)
{
  if (bInitDone == false)
  {
    AppConfig_Init(NULL);
  }
  stcAppConfig.MyInt8 = MyInt8;
  AppConfig_Write();
}
/**********************************************
 * Get MyUInt16 - My unsigned integer 16-bit variable
 * 
 * \return MyUInt16
 **********************************************
 */
uint16_t AppConfig_GetMyUInt16(void)
{
  if (bInitDone == false)
  {
    AppConfig_Init(NULL);
  }
  return stcAppConfig.MyUInt16;
}

/*********************************************
 * Set MyUInt16 - My unsigned integer 16-bit variable
 * 
 * \param MyUInt16 My unsigned integer 16-bit variable
 * 
 ********************************************* 
 */
void AppConfig_SetMyUInt16(uint16_t MyUInt16)
{
  if (bInitDone == false)
  {
    AppConfig_Init(NULL);
  }
  stcAppConfig.MyUInt16 = MyUInt16;
  AppConfig_Write();
}
/**********************************************
 * Get MyInt16 - My integer 16-bit variable
 * 
 * \return MyInt16
 **********************************************
 */
int16_t AppConfig_GetMyInt16(void)
{
  if (bInitDone == false)
  {
    AppConfig_Init(NULL);
  }
  return stcAppConfig.MyInt16;
}

/*********************************************
 * Set MyInt16 - My integer 16-bit variable
 * 
 * \param MyInt16 My integer 16-bit variable
 * 
 ********************************************* 
 */
void AppConfig_SetMyInt16(int16_t MyInt16)
{
  if (bInitDone == false)
  {
    AppConfig_Init(NULL);
  }
  stcAppConfig.MyInt16 = MyInt16;
  AppConfig_Write();
}
/**********************************************
 * Get MyUInt32 - My unsigned integer 32-bit variable
 * 
 * \return MyUInt32
 **********************************************
 */
uint32_t AppConfig_GetMyUInt32(void)
{
  if (bInitDone == false)
  {
    AppConfig_Init(NULL);
  }
  return stcAppConfig.MyUInt32;
}

/*********************************************
 * Set MyUInt32 - My unsigned integer 32-bit variable
 * 
 * \param MyUInt32 My unsigned integer 32-bit variable
 * 
 ********************************************* 
 */
void AppConfig_SetMyUInt32(uint32_t MyUInt32)
{
  if (bInitDone == false)
  {
    AppConfig_Init(NULL);
  }
  stcAppConfig.MyUInt32 = MyUInt32;
  AppConfig_Write();
}
/**********************************************
 * Get MyInt32 - My integer 32-bit variable
 * 
 * \return MyInt32
 **********************************************
 */
int32_t AppConfig_GetMyInt32(void)
{
  if (bInitDone == false)
  {
    AppConfig_Init(NULL);
  }
  return stcAppConfig.MyInt32;
}

/*********************************************
 * Set MyInt32 - My integer 32-bit variable
 * 
 * \param MyInt32 My integer 32-bit variable
 * 
 ********************************************* 
 */
void AppConfig_SetMyInt32(int32_t MyInt32)
{
  if (bInitDone == false)
  {
    AppConfig_Init(NULL);
  }
  stcAppConfig.MyInt32 = MyInt32;
  AppConfig_Write();
}


/**
 *******************************************************************************
 ** EOF (not truncated)
 *******************************************************************************
 */
