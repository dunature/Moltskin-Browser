plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
    id("org.jetbrains.kotlin.plugin.compose")
    id("org.jetbrains.kotlin.plugin.serialization")
}

android {
    namespace = "org.moltskin.android"
    compileSdk = 35

    defaultConfig {
        applicationId = "org.moltskin.android"
        minSdk = 26
        targetSdk = 35
        versionCode = 1
        versionName = "1.0.0-github"

        buildConfigField("String", "GITHUB_REPO", "\"yushui2022/Moltskin-Browser\"")
        buildConfigField("String", "DISTRIBUTION_CHANNEL", "\"github-high-privilege\"")
    }

    signingConfigs {
        create("githubRelease") {
            val ksPath = System.getenv("MOLTSKIN_KEYSTORE_PATH")
            if (!ksPath.isNullOrBlank() && file(ksPath).exists()) {
                storeFile = file(ksPath)
                storePassword = System.getenv("MOLTSKIN_KEYSTORE_PASSWORD") ?: "moltskin"
                keyAlias = System.getenv("MOLTSKIN_KEY_ALIAS") ?: "moltskin-github"
                keyPassword = System.getenv("MOLTSKIN_KEY_PASSWORD") ?: "moltskin"
            }
        }
    }

    buildTypes {
        debug {
            applicationIdSuffix = ".dev"
            versionNameSuffix = "-dev"
        }
        release {
            isMinifyEnabled = false
            proguardFiles(
                getDefaultProguardFile("proguard-android-optimize.txt"),
                "proguard-rules.pro"
            )
            val customCfg = signingConfigs.getByName("githubRelease")
            signingConfig = if (customCfg.storeFile != null) customCfg else signingConfigs.getByName("debug")
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_21
        targetCompatibility = JavaVersion.VERSION_21
    }

    kotlinOptions {
        jvmTarget = "21"
    }

    buildFeatures {
        compose = true
        buildConfig = true
    }

    packaging {
        resources {
            excludes += "/META-INF/{AL2.0,LGPL2.1}"
        }
    }
}

dependencies {
    implementation(project(":core"))
    implementation("org.jetbrains.kotlinx:kotlinx-serialization-json:1.7.3")
    implementation("org.jetbrains.kotlinx:kotlinx-coroutines-android:1.9.0")

    implementation(platform("androidx.compose:compose-bom:2024.12.01"))
    implementation("androidx.compose.ui:ui")
    implementation("androidx.compose.ui:ui-graphics")
    implementation("androidx.compose.ui:ui-tooling-preview")
    implementation("androidx.compose.material3:material3")
    implementation("androidx.compose.material:material-icons-extended")
    implementation("androidx.activity:activity-compose:1.9.3")
    implementation("androidx.core:core-ktx:1.15.0")
    implementation("androidx.lifecycle:lifecycle-runtime-ktx:2.8.7")
    implementation("androidx.webkit:webkit:1.12.1")
    implementation("androidx.fragment:fragment-ktx:1.8.5")
    implementation("androidx.biometric:biometric:1.1.0")
}
