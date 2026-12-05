package com.aurixose.app;

import android.content.Context;

import java.io.File;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;

/** Downloads the optional public LiteRT-LM model to private app storage. */
public final class ArrowModelInstaller {
    public static final String MODEL_NAME = "SmolLM2_135M_Instruct.litertlm";
    public static final String MODEL_URL =
            "https://huggingface.co/litert-community/SmolLM2-135M-Instruct/resolve/main/SmolLM2_135M_Instruct.litertlm";
    private static final long MIN_BYTES = 100L * 1024L * 1024L;
    private static final long MAX_BYTES = 180L * 1024L * 1024L;

    public interface ProgressListener {
        void onProgress(long downloaded, long total);
    }

    private ArrowModelInstaller() {}

    public static File modelFile(Context context) {
        return new File(context.getFilesDir(), MODEL_NAME);
    }

    public static boolean isInstalled(Context context) {
        File file = modelFile(context);
        return file.isFile() && file.length() >= MIN_BYTES && file.length() <= MAX_BYTES;
    }

    public static File download(Context context, ProgressListener listener) throws Exception {
        File target = modelFile(context);
        if (isInstalled(context)) return target;

        File part = new File(context.getFilesDir(), MODEL_NAME + ".part");
        if (part.exists() && !part.delete()) {
            throw new IllegalStateException("Could not clear the previous partial model download.");
        }

        HttpURLConnection connection = null;
        try {
            URL url = new URL(MODEL_URL);
            connection = (HttpURLConnection) url.openConnection();
            connection.setInstanceFollowRedirects(true);
            connection.setConnectTimeout(20000);
            connection.setReadTimeout(45000);
            connection.setRequestProperty("User-Agent", "AURIXOSE-Android/1.9");
            connection.connect();

            if (connection.getResponseCode() != HttpURLConnection.HTTP_OK) {
                throw new IllegalStateException("Model download returned HTTP " + connection.getResponseCode());
            }
            if (!"https".equalsIgnoreCase(connection.getURL().getProtocol())) {
                throw new SecurityException("The model download did not remain on HTTPS.");
            }

            long total = connection.getContentLengthLong();
            if (total > 0 && (total < MIN_BYTES || total > MAX_BYTES)) {
                throw new IllegalStateException("The model file size did not match the expected range.");
            }

            long downloaded = 0;
            byte[] buffer = new byte[1024 * 128];
            long lastUpdate = 0;
            try (InputStream input = connection.getInputStream();
                 FileOutputStream output = new FileOutputStream(part)) {
                int read;
                while ((read = input.read(buffer)) != -1) {
                    output.write(buffer, 0, read);
                    downloaded += read;
                    if (listener != null && downloaded - lastUpdate >= 1024L * 1024L) {
                        listener.onProgress(downloaded, total);
                        lastUpdate = downloaded;
                    }
                }
                output.flush();
                output.getFD().sync();
            }

            if (downloaded < MIN_BYTES || downloaded > MAX_BYTES || (total > 0 && downloaded != total)) {
                throw new IllegalStateException("The downloaded model was incomplete or had an unexpected size.");
            }
            if (target.exists() && !target.delete()) {
                throw new IllegalStateException("Could not replace the previous model file.");
            }
            if (!part.renameTo(target)) {
                throw new IllegalStateException("Could not save the downloaded model.");
            }
            if (listener != null) listener.onProgress(downloaded, downloaded);
            return target;
        } catch (Exception failure) {
            if (part.exists()) part.delete();
            throw failure;
        } finally {
            if (connection != null) connection.disconnect();
        }
    }
}
