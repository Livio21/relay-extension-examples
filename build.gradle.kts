import com.android.build.api.dsl.ApplicationExtension
import groovy.json.JsonSlurper

plugins {
    id("com.android.application") version "9.1.1" apply false
}

// One build for every source. What differs between them is in their extension.json.
configure(subprojects.filter { it.file("extension.json").isFile }) {
    val details = (JsonSlurper().parse(file("extension.json")) as Map<*, *>).mapValues { it.value.toString() }
    val entryClass = details.getValue("entryClass")
    val keys = rootProject.file("keys")

    apply(plugin = "com.android.application")

    extensions.configure<ApplicationExtension> {
        namespace = entryClass.substringBeforeLast('.')
        compileSdk = 36

        defaultConfig {
            applicationId = details.getValue("id")
            minSdk = 23
            targetSdk = 36
            versionCode = providers.gradleProperty("versionCode").getOrElse("1").toInt()
            versionName = providers.gradleProperty("versionName").getOrElse("1.0.0")
            listOf("name", "api", "id", "entryClass").forEach { manifestPlaceholders[it] = details.getValue(it) }
        }

        // Made by `python3 relay.py setup`. Without it, release builds are unsigned.
        if (keys.resolve("apk-signing.p12").isFile) {
            val password = keys.resolve("password.txt").readText().trim()
            signingConfigs.create("relay") {
                storeFile = keys.resolve("apk-signing.p12")
                storeType = "pkcs12"
                storePassword = password
                keyAlias = "relay"
                keyPassword = password
            }
            buildTypes.getByName("release").signingConfig = signingConfigs.getByName("relay")
        }

        sourceSets.getByName("main") {
            manifest.srcFile(rootProject.file("extension-manifest.xml"))
            kotlin.directories += listOf(file("src").path, rootProject.file("shared").path)
        }
        sourceSets.getByName("test") {
            kotlin.directories += file("test").path
            java.directories += rootProject.file("contract-tests").path
        }
    }

    extensions.configure<JavaPluginExtension> {
        toolchain.languageVersion.set(JavaLanguageVersion.of(17))
    }

    tasks.withType<Test>().configureEach {
        systemProperty("relay.entryClass", entryClass)
        systemProperty("relay.api", details.getValue("api"))
        testLogging.events("passed", "failed")
    }

    dependencies {
        val api = dependencies.project(mapOf("path" to ":relay-source-api"))
        // Relay supplies these classes itself, so they must not be packed into the extension.
        add("compileOnly", api)
        add("testImplementation", api)
        add("testImplementation", "junit:junit:4.13.2")
        // Android's own JSON classes don't work in tests that run on a computer.
        add("testImplementation", "org.json:json:20240303")
    }
}
