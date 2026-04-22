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
 **\file webconfig.c
 **
 ** Web Configuration
 ** A detailed description is available at
 ** @link WebConfigGroup file description @endlink
 **
 ** History:
 ** - 2021-2-3  1.00  Manuel Schreiner
 ** - 2023-05-24 1.10 Manuel Schreiner - Adding RP2040 / Raspberry Pi Pico W Support
 *******************************************************************************
 */

#define __WEBCONFIG_C__

/**
 *******************************************************************************
 ** Include files
 *******************************************************************************
 */


#include "stdint.h"
#include "webconfig.h"
#include "../appconfig.h"
#include <Arduino.h>
#if defined(ARDUINO_ARCH_ESP8266)
  #include <ESP8266WebServer.h>
#else
  #include <WebServer.h>
#endif

/**
 *******************************************************************************
 ** Local pre-processor symbols/macros ('#define') 
 *******************************************************************************
 */

#pragma GCC optimize ("-O3")

/**
 *******************************************************************************
 ** Global variable definitions (declared in header file with 'extern') 
 *******************************************************************************
 */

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


#if defined(ARDUINO_ARCH_ESP8266) || defined(ARDUINO_ARCH_ESP32)
#define PLACE_IROM ICACHE_FLASH_ATTR
#endif

#if defined(ARDUINO_ARCH_RP2040)
  #define PLACE_IROM
#endif

static const PLACE_IROM char successResponse[] = "<META http-equiv=\"refresh\" content=\"15;URL=/\">Update Success! Rebooting...";

static const PLACE_IROM char exportSuccessResponse[] = "<!DOCTYPE html><html><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1.0\"><style>body{background:#000;color:#aaa;font-family:Arial,sans-serif;display:flex;justify-content:center;align-items:center;height:100vh;margin:0;}a{color:#1189DC;font-size:1.2rem;padding:15px 30px;border:2px solid #1189DC;border-radius:6px;text-decoration:none;}</style></head><body><a href=\"/config/\">Back to Config</a></body></html>";

static const PLACE_IROM char importFormHtml[] = "<!DOCTYPE html><html lang=\"en\"><head><title>Import Config</title><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1.0\"><style>body{background:#000;color:#aaa;font-family:Arial,sans-serif;display:flex;justify-content:center;align-items:center;height:100vh;margin:0;}.import-box{background:#2a2a2a;padding:30px;border-radius:8px;width:90%;max-width:400px;}.import-box h2{color:#1189DC;margin:0 0 20px;font-size:1.2rem;}.import-box textarea{width:100%;height:200px;background:#1a1a1a;border:1px solid #444;border-radius:4px;color:#ddd;padding:10px;font-family:monospace;font-size:0.85rem;box-sizing:border-box;resize:vertical;}.import-box textarea:focus{border-color:#1189DC;outline:none;}.import-box .btn-row{display:flex;gap:10px;margin-top:15px;}.import-box button{flex:1;padding:12px;border:none;border-radius:6px;cursor:pointer;font-size:0.9rem;font-weight:bold;}.import-box .btn-import{background:#1189DC;color:#000;}.import-box .btn-back{background:#444;color:#ccc;text-decoration:none;display:flex;align-items:center;justify-content:center;}</style></head><body><div class=\"import-box\"><h2>Import Configuration</h2><form method=\"post\" action=\"/importconfig/\" enctype=\"multipart/form-data\"><textarea name=\"jsondata\" placeholder=\"Paste JSON config here or use file upload...\"></textarea><br><br><input type=\"file\" name=\"configfile\" accept=\".json\" style=\"margin-bottom:10px;\"></form><div class=\"btn-row\"><button type=\"submit\" formaction=\"/importconfig/\" formenctype=\"application/json\" class=\"btn-import\">Import JSON</button><a href=\"/config/\" class=\"btn-back\">Cancel</a></div></div></body></html>";

static const PLACE_IROM char importSuccessResponse[] = "<!DOCTYPE html><html><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1.0\"><style>body{background:#000;color:#aaa;font-family:Arial,sans-serif;display:flex;justify-content:center;align-items:center;height:100vh;margin:0;}a{color:#1189DC;font-size:1.2rem;padding:15px 30px;border:2px solid #1189DC;border-radius:6px;text-decoration:none;}</style></head><body><a href=\"/config/\">Back to Config</a></body></html>";


/**
 *******************************************************************************
 ** Local function prototypes ('static') 
 *******************************************************************************
 */
static stc_webconfig_handle_t* pstcWebConfig;

#if defined(ARDUINO_ARCH_ESP8266)
static ESP8266WebServer* _pServer;
#else
static WebServer* _pServer;
#endif

/**
 *******************************************************************************
 ** Function implementation - global ('extern') and local ('static') 
 *******************************************************************************
 */

/*************************************
 * ToString Function for type in a buffer at a special position
 * 
 * \param type variable type
 * 
 * \param pu8Data buffer
 * 
 * \param ppos pointer to position of buffer (will be automatically incremented
 * 
 * \return String
 *************************************
 */
static String typeToString(en_webconfig_type_t type, uint8_t* pu8Data, int* ppos)
{
    uint8_t tmp[130];
    memset(tmp,0,130);
    switch(type)
    {
        case enWebConfigTypeStringLen32:
           tmp[32] = 0;
           memcpy(tmp,&pu8Data[*ppos],32);
           *ppos = *ppos + 32;
           return String((char*)tmp);
        case enWebConfigTypeStringLen64:
           tmp[64] = 0;
           memcpy(tmp,&pu8Data[*ppos],64);
           *ppos = *ppos + 64;
           return String((char*)tmp);
        case enWebConfigTypeStringLen128:
          tmp[128] = 0;
          memcpy(tmp,&pu8Data[*ppos],128);
          *ppos = *ppos + 128;
          return String((char*)tmp);
        case enWebConfigTypeUInt8:
          memcpy(tmp,&pu8Data[*ppos],1);
          *ppos = *ppos + 1;
          return String(*((uint8_t*)tmp));
        case enWebConfigTypeInt8:
          memcpy(tmp,&pu8Data[*ppos],1);
          *ppos = *ppos + 1;
          return String(*((int8_t*)tmp));
        case enWebConfigTypeUInt16:
          memcpy(tmp,&pu8Data[*ppos],2);
          *ppos = *ppos + 2;
          return String(*((uint16_t*)tmp));
        case enWebConfigTypeInt16:
          memcpy(tmp,&pu8Data[*ppos],2);
          *ppos = *ppos + 2;
          return String(*((int16_t*)tmp));
        case enWebConfigTypeUInt32:
          memcpy(tmp,&pu8Data[*ppos],4);
          *ppos = *ppos + 4;
          return String(*((uint32_t*)tmp));
        case enWebConfigTypeInt32:
          memcpy(tmp,&pu8Data[*ppos],4);
          *ppos = *ppos + 4;
          return String(*((int32_t*)tmp));
        case enWebConfigTypeBool:
          memcpy(tmp,&pu8Data[*ppos],1);
          *ppos = *ppos + 1;
          if (tmp[0] == 0) return String(false);
          return String(true);
        default:
          return String("");
    }
}

/*************************************
 * Set a value in a configuration buffer
 * 
 * \param index variable index
 * 
 * \param value new value
 * 
 ************************************* 
 */
static void setValue(int index,char* value)
{
  int dataPos = 0;
  int32_t tmp;
  uint32_t utmp;
  
  for (int i = 0; i < index;i++)
  {
    typeToString(pstcWebConfig->astcData[i].type, pstcWebConfig->pu8Data, &dataPos);
  }
  switch(pstcWebConfig->astcData[index].type)
  {
    case enWebConfigTypeStringLen32:
       strncpy((char*)&pstcWebConfig->pu8Data[dataPos],value,32);
       return;
    case enWebConfigTypeStringLen64:
       strncpy((char*)&pstcWebConfig->pu8Data[dataPos],value,64);
       return;
    case enWebConfigTypeStringLen128:
       strncpy((char*)&pstcWebConfig->pu8Data[dataPos],value,128);
       return;
    case enWebConfigTypeUInt8:
       sscanf(value,"%ld",&tmp);
       *((uint8_t*)&pstcWebConfig->pu8Data[dataPos]) = tmp;
       return;
    case enWebConfigTypeInt8:
       sscanf(value,"%ld",&tmp);
       *((int8_t*)&pstcWebConfig->pu8Data[dataPos]) = tmp;
       return;
    case enWebConfigTypeUInt16:
       sscanf(value,"%ld",&tmp);
       *((uint16_t*)&pstcWebConfig->pu8Data[dataPos]) = tmp;
       return;
    case enWebConfigTypeInt16:
       sscanf(value,"%ld",&tmp);
       *((int16_t*)&pstcWebConfig->pu8Data[dataPos]) = tmp;
       return;
    case enWebConfigTypeUInt32:
       sscanf(value,"%lu",&utmp);
       memcpy(&pstcWebConfig->pu8Data[dataPos],(uint8_t*)&utmp,4);
       return;
    case enWebConfigTypeInt32:
       sscanf(value,"%ld",&tmp);
       memcpy(&pstcWebConfig->pu8Data[dataPos],(uint8_t*)&tmp,4);
       return;
  }
}

/*************************************
 * Handle /config/
 * 
 ************************************* 
 */
static void handleConfig() {
  int dataPos = 0;
  int i;
  String postForms = 
  "<!DOCTYPE html>"
  "<html lang=\"en\">"
  "<head>"
  "<title>App Configuration</title>"
  "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1.0\">"
  "<link rel=\"stylesheet\" href=\"/site.css\">"
  "<style>"
  ".config-page { padding: 56px 10px 20px; max-width: 500px; margin: 0 auto; }"
  ".config-item { background: #2a2a2a; border-radius: 8px; margin-bottom: 12px; padding: 14px 16px; }"
  ".config-item label { display: block; font-size: 0.8rem; color: #888; margin-bottom: 6px; text-transform: uppercase; letter-spacing: 0.3px; }"
  ".config-item input[type=\"text\"], .config-item input[type=\"number\"], .config-item input[type=\"date\"], .config-item input[type=\"time\"] { width: 100%; padding: 10px 12px; background: #1a1a1a; border: 1px solid #444; border-radius: 4px; color: #ddd; font-size: 0.95rem; box-sizing: border-box; }"
  ".config-item input:focus { border-color: #1189DC; outline: none; }"
  ".config-version { text-align: center; padding: 12px; color: #555; font-size: 0.75rem; }"
  ".config-actions { display: flex; gap: 10px; justify-content: center; padding: 16px; flex-wrap: wrap; }"
  ".config-actions .btn { flex: 1; min-width: 120px; max-width: 200px; padding: 12px 20px; border-radius: 6px; border: none; cursor: pointer; font-size: 0.9rem; font-weight: bold; text-decoration: none; text-align: center; display: inline-block; }"
  ".config-actions .btn-save { background: #1189DC; color: #000; }"
  ".config-actions .btn-save:hover { background: #0f7abf; }"
  ".config-actions .btn-firmware { background: #444; color: #ccc; }"
  ".config-actions .btn-firmware:hover { background: #555; }"
  ".config-actions .btn-import { background: #2a6a2a; color: #ddd; }"
  ".config-actions .btn-import:hover { background: #1e501e; }"
  ".config-actions .btn-export { background: #6a6a2a; color: #ddd; }"
  ".config-actions .btn-export:hover { background: #50501e; }"
  "</style>"
  "</head>"
  "<body>"
  "<div class=\"bar\">"
  "<div class=\"topcornerleft\">"
  "<a href=\"/\">"
  "<svg class=mdi-icon-32 viewBox=\"0 0 32 32\">"
  "  <path fill=\"currentColor\" d=\"M2,12A10,10 0 0,1 12,2A10,10 0 0,1 22,12A10,10 0 0,1 12,22A10,10 0 0,1 2,12M18,11H10L13.5,7.5L12.08,6.08L6.16,12L12.08,17.92L13.5,16.5L10,13H18V11Z\" />"
  "</svg>"
  "</a></div>"
  "<div class=\"title\"><script>document.write(document.title);</script></div>"
  "<div class=\"topcorner\">"
  "<a href=\"/config/\">"
  "<svg class=\"mdi-icon-32\" viewBox=\"0 0 32 32\">"
  "<path fill=\"#1189DC\" d=\"M12,15.5A3.5,3.5 0 0,1 8.5,12A3.5,3.5 0 0,1 12,8.5A3.5,3.5 0 0,1 15.5,12A3.5,3.5 0 0,1 12,15.5M19.43,12.97C19.47,12.65 19.5,12.33 19.5,12C19.5,11.67 19.47,11.34 19.43,11L21.54,9.37C21.73,9.22 21.78,8.95 21.66,8.73L19.66,5.27C19.54,5.05 19.27,4.96 19.05,5.05L16.56,6.05C16.04,5.66 15.5,5.32 14.87,5.07L14.5,2.42C14.46,2.18 14.25,2 14,2H10C9.75,2 9.54,2.18 9.5,2.42L9.13,5.07C8.5,5.32 7.96,5.66 7.44,6.05L4.95,5.05C4.73,4.96 4.46,5.05 4.34,5.27L2.34,8.73C2.21,8.95 2.27,9.22 2.46,9.37L4.57,11C4.53,11.34 4.5,11.67 4.5,12C4.5,12.33 4.53,12.65 4.57,12.97L2.46,14.63C2.27,14.78 2.21,15.05 2.34,15.27L4.34,18.73C4.46,18.95 4.73,19.03 4.95,18.95L7.44,17.94C7.96,18.34 8.5,18.68 9.13,18.93L9.5,21.58C9.54,21.82 9.75,22 10,22H14C14.25,22 14.46,21.82 14.5,21.58L14.87,18.93C15.5,18.67 16.04,18.34 16.56,17.94L19.05,18.95C19.27,19.03 19.54,18.95 19.66,18.73L21.66,15.27C21.78,15.05 21.73,14.78 21.54,14.63L19.43,12.97Z\" />"
  "</svg>"
  "</a>"
  "</div>"
  "</div>"
  "<div class=\"config-page\">"
  "<form method=\"post\" enctype=\"application/x-www-form-urlencoded\" action=\"/postform/\">";
  
  for(i = 0;i < pstcWebConfig->ItemCount;i++)
  {
    String valueStr = typeToString(pstcWebConfig->astcData[i].type,pstcWebConfig->pu8Data,&dataPos);
    String inputType = "text";
    switch(pstcWebConfig->astcData[i].type)
    {
      case enWebConfigTypeTime:
        inputType = "time";
        break;
      case enWebConfigTypeDate:
        inputType = "date";
        break;
      default:
        inputType = "text";
        break;
    }
    postForms += "<div class=\"config-item\">"
      "<label>" + String(pstcWebConfig->astcData[i].description) + "</label>"
      "<input type=\"" + inputType + "\" value=\"" + valueStr + "\" name=\"" + String(pstcWebConfig->astcData[i].name) + "\">"
    "</div>";
  }
  
  postForms += "<div class=\"config-version\">v" APP_VERSION "</div>"
  "<div class=\"config-actions\">"
    "<a href=\"/exportconfig\" class=\"btn btn-export\">Export</a>"
    "<a href=\"/importconfig\" class=\"btn btn-import\">Import</a>"
    "<a href=\"/firmware\" class=\"btn btn-firmware\">FW Update</a>"
    "<button type=\"submit\" class=\"btn btn-save\">Save</button>"
  "</div>"
  "</form>"
  "</div>"
  "</body>"
  "</html>";
  if (!_pServer->authenticate(AppConfig_GetWwwUser(), AppConfig_GetWwwPass())) {
      return _pServer->requestAuthentication();
    }
  _pServer->send(200,"text/html",postForms);
}

static void handleExportConfig() {
  if (!_pServer->authenticate(AppConfig_GetWwwUser(), AppConfig_GetWwwPass())) {
      return _pServer->requestAuthentication();
    }
  int dataPos = 0;
  int i;
  String json = "{\"version\":\"" APP_VERSION "\",\"config\":{";
  bool first = true;
  for(i = 0;i < pstcWebConfig->ItemCount;i++) {
    String valueStr = typeToString(pstcWebConfig->astcData[i].type,pstcWebConfig->pu8Data,&dataPos);
    if(!first) json += ",";
    json += "\"" + String(pstcWebConfig->astcData[i].name) + "\":\"" + valueStr + "\"";
    first = false;
  }
  json += "}}";
  _pServer->setContentLength(json.length());
  _pServer->send(200, "application/json", json);
}

static void handleImportConfigGet() {
  if (!_pServer->authenticate(AppConfig_GetWwwUser(), AppConfig_GetWwwPass())) {
      return _pServer->requestAuthentication();
    }
  _pServer->send(200,"text/html",importFormHtml);
}

static void handleImportConfigPost() {
  if (!_pServer->authenticate(AppConfig_GetWwwUser(), AppConfig_GetWwwPass())) {
      return _pServer->requestAuthentication();
    }
  if (_pServer->method() != HTTP_POST) {
    _pServer->send(405, "text/plain", "Method Not Allowed");
    return;
  }
  if(_pServer->hasArg("jsondata")) {
    String json = _pServer->arg("jsondata");
    int dataPos = 0;
    for(int i = 0; i < pstcWebConfig->ItemCount; i++) {
      String key = "\"" + String(pstcWebConfig->astcData[i].name) + "\":\"";
      int start = json.indexOf(key);
      if(start >= 0) {
        start += key.length();
        int end = json.indexOf("\"", start);
        if(end > start) {
          String val = json.substring(start, end);
          setValue(i, (char*)val.c_str());
        }
      }
    }
    AppConfig_Write();
    _pServer->send(200, "text/html", importSuccessResponse);
  } else {
    _pServer->send(200, "text/html", importFormHtml);
  }
}

/*************************************
 * Handle /postform/
 * 
 ************************************* 
 */
void handleForm() {
  int i;
  if (!_pServer->authenticate(AppConfig_GetWwwUser(), AppConfig_GetWwwPass())) {
      return _pServer->requestAuthentication();
    }
  if (_pServer->method() != HTTP_POST) {
    _pServer->send(405, "text/plain", "Method Not Allowed");
  } else {
    for (i = 0; i < _pServer->args(); i++) {
      for(int confIndex = 0;confIndex < pstcWebConfig->ItemCount;confIndex++)
      {
        if (strcmp((char*)_pServer->argName(i).c_str(),pstcWebConfig->astcData[confIndex].name) == 0)
        {
          setValue(confIndex,(char*)_pServer->arg(i).c_str());
        }
      }
    }

    AppConfig_Write();
    _pServer->client().setNoDelay(true);
    _pServer->send_P(200, PSTR("text/html"), successResponse);
    delay(100);
    _pServer->client().stop();
    #if defined(ARDUINO_ARCH_ESP32) || defined(ARDUINO_ARCH_ESP8266)
      ESP.restart();
    #endif
    #if defined(ARDUINO_ARCH_RP2040)
      rp2040.restart();
    #endif
  }
}

/*************************************
 * Initiate
 * 
 * \param pWebServerHandle Webserver handle
 * 
 * \param pstcHandle Web configuration handle
 * 
 ************************************* 
 */
#if defined(ARDUINO_ARCH_ESP8266)
void WebConfig_Init(ESP8266WebServer* pWebServerHandle, stc_webconfig_handle_t* pstcHandle)
#else
void WebConfig_Init(WebServer* pWebServerHandle, stc_webconfig_handle_t* pstcHandle)
#endif
{
  pstcWebConfig = pstcHandle;
  _pServer = pWebServerHandle;
  _pServer->on("/config/",handleConfig);
  _pServer->on("/config",handleConfig);
  _pServer->on("/postform/", handleForm);
  _pServer->on("/exportconfig", handleExportConfig);
  _pServer->on("/importconfig", handleImportConfigGet);
  _pServer->on("/importconfig/", handleImportConfigPost);
  #if defined(APP_VERSION)
  _pServer->on("/appversion", []() {
      _pServer->send(200, "text/plain", APP_VERSION);
  });
  #endif
  #if defined(APP_NAME)
  _pServer->on("/appname", []() {
      _pServer->send(200, "text/plain", APP_NAME);
  });
  #endif
}

/**
 *******************************************************************************
 ** EOF (not truncated)
 *******************************************************************************
 */
