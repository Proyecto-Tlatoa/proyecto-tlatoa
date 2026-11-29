plugins {
    alias(libs.plugins.android.application)
    alias(libs.plugins.kotlin.android)
    alias(libs.plugins.compose.compiler)
}

android {
    namespace = "org.tlatoa"
    compileSdk = 35

    defaultConfig {
        applicationId = "org.tlatoa"
        minSdk = 21
        targetSdk = 35
        versionCode = 1
        versionName = "1.0.0-alpha"

        ndk {
            abiFilters.addAll(listOf("arm64-v8a", "armeabi-v7a", "x86_64"))
        }
    }

    val keystorePath = System.getenv("TLATOA_KEYSTORE_PATH")
    val keystorePass = System.getenv("TLATOA_KEYSTORE_PASS")
    val keyAliasName = System.getenv("TLATOA_KEY_ALIAS")
    val keyPass = System.getenv("TLATOA_KEY_PASS")

    signingConfigs {
        if (!keystorePath.isNullOrBlank() && !keystorePass.isNullOrBlank()
            && !keyAliasName.isNullOrBlank() && !keyPass.isNullOrBlank()
        ) {
            create("release") {
                storeFile = file(keystorePath)
                storePassword = keystorePass
                keyAlias = keyAliasName
                keyPassword = keyPass
            }
        }
    }

    buildTypes {
        release {
            isMinifyEnabled = true
            signingConfig = signingConfigs.findByName("release")
            proguardFiles(
                getDefaultProguardFile("proguard-android-optimize.txt"),
                "proguard-rules.pro"
            )
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    kotlinOptions {
        jvmTarget = "17"
    }

    buildFeatures {
        compose = true
    }

    sourceSets {
        getByName("main") {
            jniLibs.srcDirs("src/main/jniLibs")
            assets.srcDirs("src/main/assets")
        }
    }
}

dependencies {
    implementation(project(":shared"))
    implementation(libs.androidx.activity.compose)
}
