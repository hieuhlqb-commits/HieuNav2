package vn.hieuhlqb.hieunav

import android.Manifest
import android.app.Activity
import android.os.Bundle
import android.webkit.*
import android.location.Location
import android.location.LocationListener
import android.location.LocationManager
import android.content.Context
import android.content.pm.PackageManager
import android.widget.Toast
import android.graphics.Color
import android.view.ViewGroup
import android.view.View
import android.widget.FrameLayout
import android.widget.ProgressBar
import android.os.Handler
import android.os.Looper
import java.net.HttpURLConnection
import java.net.URL
import java.net.URLEncoder

class MainActivity : Activity() {
    private lateinit var web: WebView
    private lateinit var locationManager: LocationManager
    private val mainHandler = Handler(Looper.getMainLooper())
    private val permissionCode = 1001

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        window.statusBarColor = Color.rgb(15, 23, 42)
        window.navigationBarColor = Color.rgb(15, 23, 42)

        web = WebView(this)
        web.layoutParams = ViewGroup.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT,
            ViewGroup.LayoutParams.MATCH_PARENT
        )
        web.settings.javaScriptEnabled = true
        web.settings.domStorageEnabled = true
        web.settings.allowFileAccess = true
        web.webChromeClient = WebChromeClient()
        web.webViewClient = WebViewClient()
        web.addJavascriptInterface(MapBridge(), "HieuNav")

        setContentView(web)
        web.loadUrl("file:///android_asset/map.html")

        locationManager = getSystemService(Context.LOCATION_SERVICE) as LocationManager

        if (!hasLocationPermission()) {
            requestPermissions(
                arrayOf(
                    Manifest.permission.ACCESS_FINE_LOCATION,
                    Manifest.permission.ACCESS_COARSE_LOCATION
                ),
                permissionCode
            )
        } else {
            startLocation()
        }
    }

    private fun hasLocationPermission(): Boolean {
        return checkSelfPermission(Manifest.permission.ACCESS_FINE_LOCATION) ==
            PackageManager.PERMISSION_GRANTED ||
            checkSelfPermission(Manifest.permission.ACCESS_COARSE_LOCATION) ==
            PackageManager.PERMISSION_GRANTED
    }

    override fun onRequestPermissionsResult(
        requestCode: Int,
        permissions: Array<out String>,
        results: IntArray
    ) {
        super.onRequestPermissionsResult(requestCode, permissions, results)
        if (requestCode == permissionCode && hasLocationPermission()) {
            startLocation()
        } else {
            Toast.makeText(this, "HieuNav cần quyền vị trí để định vị GPS", Toast.LENGTH_LONG).show()
        }
    }

    private fun startLocation() {
        try {
            val provider = when {
                locationManager.isProviderEnabled(LocationManager.GPS_PROVIDER) ->
                    LocationManager.GPS_PROVIDER
                locationManager.isProviderEnabled(LocationManager.NETWORK_PROVIDER) ->
                    LocationManager.NETWORK_PROVIDER
                else -> return
            }

            val last = locationManager.getLastKnownLocation(provider)
            if (last != null) sendLocation(last)

            locationManager.requestLocationUpdates(
                provider,
                3000L,
                5f,
                object : LocationListener {
                    override fun onLocationChanged(location: Location) {
                        sendLocation(location)
                    }
                }
            )
        } catch (_: SecurityException) {
            Toast.makeText(this, "Chưa được cấp quyền GPS", Toast.LENGTH_SHORT).show()
        }
    }

    private fun sendLocation(location: Location) {
        val lat = location.latitude
        val lon = location.longitude
        val accuracy = location.accuracy
        mainHandler.post {
            if (::web.isInitialized) {
                web.evaluateJavascript(
                    "window.setMyLocation($lat,$lon,$accuracy)", null
                )
            }
        }
    }

    inner class MapBridge {
        @JavascriptInterface
        fun search(query: String) {
            Thread {
                var connection: HttpURLConnection? = null
                try {
                    val encoded = URLEncoder.encode(query, "UTF-8")
                    val url = URL(
                        "https://nominatim.openstreetmap.org/search?q=$encoded&format=jsonv2&limit=6"
                    )
                    connection = url.openConnection() as HttpURLConnection
                    connection.connectTimeout = 12000
                    connection.readTimeout = 12000
                    connection.setRequestProperty(
                        "User-Agent", "HieuNav/0.1 Android navigation app"
                    )
                    connection.setRequestProperty("Accept-Language", "vi")
                    val body = connection.inputStream.bufferedReader().use { it.readText() }
                    val safe = body.replace("\\", "\\\\")
                        .replace("'", "\\'")
                        .replace("\n", "")
                    mainHandler.post {
                        web.evaluateJavascript("window.showSearchResults('$safe')", null)
                    }
                } catch (_: Exception) {
                    mainHandler.post {
                        web.evaluateJavascript("window.searchFailed()", null)
                    }
                } finally {
                    connection?.disconnect()
                }
            }.start()
        }

        @JavascriptInterface
        fun locate() {
            mainHandler.post {
                if (hasLocationPermission()) startLocation()
                else requestPermissions(
                    arrayOf(
                        Manifest.permission.ACCESS_FINE_LOCATION,
                        Manifest.permission.ACCESS_COARSE_LOCATION
                    ),
                    permissionCode
                )
            }
        }
    }

    override fun onDestroy() {
        if (::locationManager.isInitialized) {
            try {
                locationManager.removeUpdates(locationListener)
            } catch (_: Exception) {}
        }
        if (::web.isInitialized) web.destroy()
        super.onDestroy()
    }

    private val locationListener = object : LocationListener {
        override fun onLocationChanged(location: Location) {
            sendLocation(location)
        }
    }
}
