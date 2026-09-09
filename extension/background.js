chrome.runtime.onMessage.addListener((request, sender, sendResponse) => {
  if (request.action === 'capture_screen') {
    chrome.tabs.captureVisibleTab(
      null,
      { format: 'png' },
      function (dataUrl) {
        if (chrome.runtime.lastError) {
          sendResponse({ error: chrome.runtime.lastError.message });
          return;
        }
        sendResponse({ dataUrl: dataUrl });
      }
    );
    return true; // Indicates we will send response asynchronously
  }
});
