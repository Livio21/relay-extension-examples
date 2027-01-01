import org.gradle.api.initialization.resolve.RepositoriesMode

pluginManagement {
    repositories {
        google()
        mavenCentral()
        gradlePluginPortal()
    }
}

dependencyResolutionManagement {
    repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS)
    repositories {
        google()
        mavenCentral()
    }
}

rootProject.name = "relay-extension-examples"
include(":relay-source-api")

// Every folder in sources/ with an extension.json is built. There is no list to keep.
rootDir.resolve("sources").listFiles().orEmpty()
    .filter { it.resolve("extension.json").isFile }
    .sortedBy { it.name }
    .forEach { folder ->
        include(":${folder.name}")
        project(":${folder.name}").projectDir = folder
    }
