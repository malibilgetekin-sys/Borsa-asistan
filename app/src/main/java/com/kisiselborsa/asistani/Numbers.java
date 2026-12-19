package com.kisiselborsa.asistani;

/** Double.isFinite requires Android API 24. */
final class Numbers {
    static boolean finite(double value) {
        return !Double.isInfinite(value) && !Double.isNaN(value);
    }
}
