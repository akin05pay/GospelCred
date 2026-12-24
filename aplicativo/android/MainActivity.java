package app.gospelcred.demo;
import android.app.Activity;
import android.os.Bundle;
import android.webkit.*;
import android.net.Uri;
import java.io.*;

public class MainActivity extends Activity {
    private WebView web;
    private static boolean local(Uri url) {
        return "https".equals(url.getScheme()) && "demo.invalid".equals(url.getAuthority());
    }
    @Override public void onCreate(Bundle saved) {
        super.onCreate(saved);
        getWindow().setStatusBarColor(0xff103f36);
        web = new WebView(this);
        setContentView(web);
        WebSettings settings = web.getSettings();
        settings.setAllowFileAccess(false);
        settings.setAllowContentAccess(false);
        settings.setJavaScriptEnabled(true);
        settings.setDomStorageEnabled(true);
        settings.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        web.setWebViewClient(new WebViewClient() {
            @Override public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) {
                return !local(r.getUrl());
            }
            @Override public WebResourceResponse shouldInterceptRequest(WebView v, WebResourceRequest r) {
                Uri uri = r.getUrl();
                String path = uri.getPath();
                if (local(uri) && path != null && path.matches("/[a-z0-9.-]+")) {
                    String mime = path.endsWith(".js") ? "application/javascript" :
                        path.endsWith(".css") ? "text/css" :
                        path.endsWith(".svg") ? "image/svg+xml" :
                        path.endsWith(".png") ? "image/png" :
                        path.endsWith(".webp") ? "image/webp" :
                        path.endsWith(".webmanifest") ? "application/manifest+json" : "text/html";
                    try {
                        return new WebResourceResponse(mime, mime.startsWith("image/") ? null : "UTF-8", getAssets().open(path.substring(1)));
                    } catch (IOException ignored) {}
                }
                return new WebResourceResponse("text/plain","UTF-8",null);
            }
        });
        web.loadUrl("https://demo.invalid/index.html");
    }
    @Override public void onBackPressed() {
        if (web.canGoBack()) web.goBack(); else finish();
    }
    @Override protected void onDestroy() {
        web.destroy();
        super.onDestroy();
    }
}
