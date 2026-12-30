package com.kisiselborsa.asistani;

import android.app.Activity;
import android.app.Application;
import android.view.*;
import android.widget.*;
import org.junit.Test;
import org.junit.runner.RunWith;
import org.robolectric.*;
import org.robolectric.annotation.Config;
import static org.junit.Assert.*;

@RunWith(RobolectricTestRunner.class)
@Config(sdk=36, application=Application.class)
public class OcrActivityTest {
    private LinearLayout form(OcrActivity screen) {
        ViewGroup content=screen.findViewById(android.R.id.content);
        assertEquals("OCR form must be attached",1,content.getChildCount());
        ScrollView scroll=(ScrollView)content.getChildAt(0);
        assertTrue(scroll.isShown());
        assertTrue((screen.getWindow().getAttributes().flags & WindowManager.LayoutParams.FLAG_SECURE)!=0);
        return (LinearLayout)scroll.getChildAt(0);
    }

    @Test public void formVisibleBeforePermissionAndAfterRecreation(){
        try(org.robolectric.android.controller.ActivityController<OcrActivity> controller=Robolectric.buildActivity(OcrActivity.class).setup()){
            LinearLayout layout=form(controller.get());
            assertTrue(layout.getChildAt(1) instanceof EditText);
            Button start=(Button)layout.getChildAt(2);
            assertTrue(start.isShown() && start.isEnabled());
            start.performClick();
            assertNotNull(((EditText)layout.getChildAt(1)).getError());
            assertFalse(ScreenSession.running);
            controller.recreate();
            assertTrue(form(controller.get()).getChildAt(2).isShown());
            controller.get().onActivityResult(71,Activity.RESULT_CANCELED,null);
            assertFalse(ScreenSession.running);
            assertTrue(ScreenSession.report.contains("İzin alınamadı"));
        }
    }

    @Test public void requestsSystemConsentOnlyForPlayInstallation(){
        try(org.robolectric.android.controller.ActivityController<OcrActivity> controller=Robolectric.buildActivity(OcrActivity.class).setup()){
            OcrActivity screen=controller.get();
            LinearLayout layout=form(screen);
            EditText input=(EditText)layout.getChildAt(1);
            Button start=(Button)layout.getChildAt(2);
            input.setText("EFOR KTLEV");
            start.performClick();
            assertNull(Shadows.shadowOf(screen).peekNextStartedActivityForResult());
            assertNotNull(input.getError());
            android.content.pm.PackageInfo app=new android.content.pm.PackageInfo();
            app.packageName="foreks.android";
            org.robolectric.shadows.ShadowPackageManager pm=Shadows.shadowOf(screen.getPackageManager());
            pm.installPackage(app);
            pm.setInstallSourceInfo(app.packageName,"com.android.vending","com.android.vending");
            input.setError(null);
            start.performClick();
            assertNull(input.getError());
            org.robolectric.shadows.ShadowActivity.IntentForResult request=Shadows.shadowOf(screen).getNextStartedActivityForResult();
            assertNotNull(request);
            assertEquals(71,request.requestCode);
            assertEquals(screen.getSystemService(android.media.projection.MediaProjectionManager.class)
                .createScreenCaptureIntent().getComponent(),request.intent.getComponent());
            assertFalse(ScreenSession.running);
        }
    }
}
