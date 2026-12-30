/**
 * 지식팡팡 쇼츠 팩토리 — Google Apps Script & Google Sheets 연동 브리지
 * 스크립트 속성(PropertiesService)에 PYTHON_SERVER_URL을 등록해 사용합니다.
 */

function doGet() {
  return HtmlService.createHtmlOutputFromFile('index')
    .setTitle('지식팡팡 쇼츠 팩토리 | GAS 컨트롤 패널')
    .setXFrameOptionsMode(HtmlService.XFrameOptionsMode.ALLOWALL);
}

/**
 * GitHub Actions 배포 직후 Cloud Run 서비스 URL을 자동 주입받는 웹훅 (gas-url-sync)
 */
function doPost(e) {
  try {
    var body = JSON.parse((e && e.postData && e.postData.contents) || '{}');
    var serviceUrl = String(body.serviceUrl || '').replace(/\/+$/, '');
    if (!serviceUrl) {
      return ContentService.createTextOutput(
        JSON.stringify({ ok: false, message: 'serviceUrl 누락' })
      ).setMimeType(ContentService.MimeType.JSON);
    }
    PropertiesService.getScriptProperties().setProperty('PYTHON_SERVER_URL', serviceUrl);
    if (body.serviceName) {
      PropertiesService.getScriptProperties().setProperty('SERVICE_NAME', String(body.serviceName));
    }
    return ContentService.createTextOutput(
      JSON.stringify({ ok: true, PYTHON_SERVER_URL: serviceUrl })
    ).setMimeType(ContentService.MimeType.JSON);
  } catch (err) {
    return ContentService.createTextOutput(
      JSON.stringify({ ok: false, message: String(err) })
    ).setMimeType(ContentService.MimeType.JSON);
  }
}

function getPythonServerUrl_() {
  var url = PropertiesService.getScriptProperties().getProperty('PYTHON_SERVER_URL');
  return url ? url.replace(/\/+$/, '') : '';
}

function checkServerHealth() {
  var baseUrl = getPythonServerUrl_();
  if (!baseUrl) {
    return {
      ok: false,
      status: 'disconnected',
      message: '스크립트 속성 PYTHON_SERVER_URL이 설정되지 않았습니다.'
    };
  }
  try {
    var resp = UrlFetchApp.fetch(baseUrl + '/health', {
      method: 'get',
      muteHttpExceptions: true
    });
    var code = resp.getResponseCode();
    if (code >= 200 && code < 300) {
      return {
        ok: true,
        status: 'connected',
        serverUrl: baseUrl,
        data: JSON.parse(resp.getContentText())
      };
    }
    return { ok: false, status: 'error', message: 'HTTP ' + code };
  } catch (err) {
    return { ok: false, status: 'error', message: String(err) };
  }
}

function fetchProjectsFromServer() {
  var baseUrl = getPythonServerUrl_();
  if (!baseUrl) return { ok: false, projects: [], message: 'PYTHON_SERVER_URL 미설정' };
  try {
    var resp = UrlFetchApp.fetch(baseUrl + '/api/projects', {
      method: 'get',
      muteHttpExceptions: true
    });
    var json = JSON.parse(resp.getContentText());
    return { ok: true, projects: json.projects || [] };
  } catch (err) {
    return { ok: false, projects: [], message: String(err) };
  }
}

function createShortsOnServer(payload) {
  var baseUrl = getPythonServerUrl_();
  if (!baseUrl) return { ok: false, message: 'PYTHON_SERVER_URL 미설정' };
  try {
    var resp = UrlFetchApp.fetch(baseUrl + '/api/projects/create', {
      method: 'post',
      contentType: 'application/json',
      payload: JSON.stringify(payload),
      muteHttpExceptions: true
    });
    return JSON.parse(resp.getContentText());
  } catch (err) {
    return { ok: false, message: String(err) };
  }
}

/**
 * 현재 연결된 Google Sheets의 '주제큐' 시트에서 상태가 빈 행을 읽어 일괄 쇼츠 제작 요청
 * 컬럼: A=주제, B=카테고리, C=스타일(knowledge/affiliate), D=제휴링크, E=상태
 */
function runSheetBatchQueue() {
  var baseUrl = getPythonServerUrl_();
  if (!baseUrl) return { ok: false, message: 'PYTHON_SERVER_URL 미설정' };
  try {
    var ss = SpreadsheetApp.getActiveSpreadsheet();
    if (!ss) return { ok: false, message: '연결된 Google Sheets가 없습니다.' };
    var sheet = ss.getSheetByName('주제큐') || ss.getActiveSheet();
    var rows = sheet.getDataRange().getValues();
    var topics = [];
    var rowIndices = [];
    for (var i = 1; i < rows.length; i++) {
      var topic = String(rows[i][0] || '').trim();
      var status = String(rows[i][4] || '').trim();
      if (topic && !status) {
        topics.push(topic);
        rowIndices.push(i + 1);
      }
    }
    if (topics.length === 0) {
      return { ok: false, message: '시트에 대기 중인 새 주제가 없습니다.' };
    }
    var resp = UrlFetchApp.fetch(baseUrl + '/api/batch/create', {
      method: 'post',
      contentType: 'application/json',
      payload: JSON.stringify({
        topics: topics,
        category: String(rows[rowIndices[0] - 1][1] || '일상꿀팁'),
        style: String(rows[rowIndices[0] - 1][2] || 'knowledge'),
        affiliate_url: String(rows[rowIndices[0] - 1][3] || ''),
        enable_affiliate: Boolean(rows[rowIndices[0] - 1][3]),
        use_ai_images: true
      }),
      muteHttpExceptions: true
    });
    var result = JSON.parse(resp.getContentText());
    if (result.ok) {
      rowIndices.forEach(function (r) {
        sheet.getRange(r, 5).setValue('제작요청완료');
      });
    }
    return result;
  } catch (err) {
    return { ok: false, message: String(err) };
  }
}
