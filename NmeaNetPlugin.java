package fr.azzura.skipper;
import android.content.Context;
import android.net.*;
import android.net.wifi.WifiManager;
import com.getcapacitor.*;
import com.getcapacitor.annotation.CapacitorPlugin;
import java.io.*;
import java.net.*;
import java.nio.charset.StandardCharsets;
import java.util.concurrent.*;

@CapacitorPlugin(name = "NmeaNet")
public class NmeaNetPlugin extends Plugin {
    private final ExecutorService tx = Executors.newSingleThreadExecutor();
    private volatile int gen = 0;
    private volatile Socket tcp;
    private volatile DatagramSocket udp;
    private volatile String host = "";
    private volatile InetAddress lastSender;
    private volatile int port = 10110;
    private WifiManager.MulticastLock lock;

    // Le Wi-Fi du bord n'a souvent pas Internet : on force le passage par lui
    private Network wifi() {
        ConnectivityManager cm = (ConnectivityManager) getContext().getSystemService(Context.CONNECTIVITY_SERVICE);
        for (Network n : cm.getAllNetworks()) {
            NetworkCapabilities c = cm.getNetworkCapabilities(n);
            if (c != null && c.hasTransport(NetworkCapabilities.TRANSPORT_WIFI)) return n;
        }
        return null;
    }

    @PluginMethod
    public synchronized void start(PluginCall call) {
        close();
        final int my = gen;
        final String proto = call.getString("proto", "tcp");
        host = call.getString("host", "");
        port = call.getInt("port", 10110);
        new Thread(() -> {
            try {
                if (proto.equals("udp")) runUdp(my); else runTcp(my);
            } catch (Exception e) {
                if (my == gen) event("error", "message", "Réseau : " + e.getMessage());
            }
        }).start();
        call.resolve();
    }

    private void runTcp(int my) throws Exception {
        try (Socket s = new Socket()) {
            Network n = wifi();
            if (n != null) n.bindSocket(s);
            synchronized (this) { if (my != gen) return; tcp = s; }
            s.connect(new InetSocketAddress(host, port), 8000);
            event("state", "state", "open");
            InputStream in = s.getInputStream();
            byte[] b = new byte[4096];
            int len;
            while (my == gen && (len = in.read(b)) >= 0) data(new String(b, 0, len, StandardCharsets.ISO_8859_1), false);
            if (my == gen) event("error", "message", "Connexion fermée par le boîtier");
        }
    }

    private void runUdp(int my) throws Exception {
        WifiManager wm = (WifiManager) getContext().getApplicationContext().getSystemService(Context.WIFI_SERVICE);
        try (DatagramSocket s = new DatagramSocket(null)) {
            s.setReuseAddress(true);
            s.setBroadcast(true);
            s.bind(new InetSocketAddress(port));
            Network n = wifi();
            if (n != null) n.bindSocket(s);
            synchronized (this) {
                if (my != gen) return;
                udp = s;
                lock = wm.createMulticastLock("skipper");
                lock.acquire();
            }
            event("state", "state", "open");
            byte[] b = new byte[4096];
            while (my == gen) {
                DatagramPacket p = new DatagramPacket(b, b.length);
                s.receive(p);
                lastSender = p.getAddress();
                data(new String(p.getData(), 0, p.getLength(), StandardCharsets.ISO_8859_1), true);
            }
        }
    }

    @PluginMethod
    public void send(PluginCall call) {
        final byte[] out = call.getString("text", "").getBytes(StandardCharsets.US_ASCII);
        tx.execute(() -> {
            try {
                Socket s = tcp;
                DatagramSocket u = udp;
                if (s != null && s.isConnected()) {
                    s.getOutputStream().write(out);
                    s.getOutputStream().flush();
                } else if (u != null) {
                    InetAddress to = !host.isEmpty() ? InetAddress.getByName(host)
                        : lastSender != null ? lastSender : InetAddress.getByName("255.255.255.255");
                    u.send(new DatagramPacket(out, out.length, to, port));
                } else throw new IOException("non connecté");
                call.resolve();
            } catch (Exception e) {
                call.reject("Envoi impossible : " + e.getMessage());
            }
        });
    }

    @PluginMethod
    public void stop(PluginCall call) { close(); call.resolve(); }

    private synchronized void close() {
        gen++;
        try { if (tcp != null) tcp.close(); } catch (Exception ignored) {}
        if (udp != null) udp.close();
        tcp = null; udp = null; lastSender = null;
        if (lock != null && lock.isHeld()) lock.release();
        lock = null;
    }

    private void data(String text, boolean whole) {
        JSObject o = new JSObject();
        o.put("text", text);
        o.put("whole", whole);
        notifyListeners("data", o);
    }

    private void event(String name, String key, String value) {
        JSObject o = new JSObject();
        o.put(key, value);
        notifyListeners(name, o);
    }

    @Override
    protected void handleOnDestroy() { close(); }
}
