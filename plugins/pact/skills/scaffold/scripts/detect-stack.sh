#!/usr/bin/env bash
# Detects the primary tech stack and Pact setup state of the current repository.
# Usage: bash detect-stack.sh
# Output: KEY=VALUE pairs on stdout — safe to eval in a parent script.

set -euo pipefail

STACK="unknown"
FRAMEWORK="unknown"
TEST_DIR="unknown"
BUILD_FILE="unknown"
HAS_PACT="false"
EXISTING_PACT_FILES=""
JAVA_BASE_PACKAGE=""

# ─── Java / Maven ────────────────────────────────────────────────────────────
if [[ -f "pom.xml" ]]; then
    STACK="java"
    BUILD_FILE="pom.xml"

    if grep -qi "dropwizard" pom.xml 2>/dev/null; then
        FRAMEWORK="dropwizard"
    elif grep -qi "spring-boot" pom.xml 2>/dev/null; then
        FRAMEWORK="spring-boot"
    else
        FRAMEWORK="maven"
    fi

    TEST_DIR="src/test/java"

    # Check for Pact dependency in root and all module poms (handles multi-module projects).
    # Covers both Pact JVM 3.x (pact-jvm-*) and 4.x (au.com.dius.pact.*) artifact IDs.
    if grep -rqi "au.com.dius.pact\|pact-jvm-provider\|pact-jvm-consumer" . \
        --include="pom.xml" --exclude-dir=target 2>/dev/null; then
        HAS_PACT="true"
    fi

    # Try to infer base package from existing source files.
    # Handles both single-module (src/main/java) and multi-module ({module}/src/main/java) layouts.
    # Prefers com.yourcompany packages; falls back to any package if not found.
    JAVA_SOURCE_FILE=$(find . -path "*/src/main/java/com/yourcompany/*.java" -not -path "*/target/*" 2>/dev/null \
        | head -1 || true)
    if [[ -z "$JAVA_SOURCE_FILE" ]]; then
        JAVA_SOURCE_FILE=$(find . -path "*/src/main/java/*.java" -not -path "*/target/*" \
            -not -path "*/net/oauth*" -not -path "*/org/apache*" 2>/dev/null \
            | head -1 || true)
    fi
    if [[ -n "$JAVA_SOURCE_FILE" ]]; then
        JAVA_BASE_PACKAGE=$(echo "$JAVA_SOURCE_FILE" \
            | sed 's|.*/src/main/java/||; s|/[^/]*\.java$||; s|/|.|g' \
            | awk -F. 'NF>=3{print $1"."$2"."$3} NF==2{print $0}' \
            | head -1 || true)
    fi

    # Find existing pact test files (handles single-module and multi-module layouts)
    EXISTING_PACT_FILES=$(find . -path "*/src/test/*" -not -path "*/target/*" \
        \( -name "*Pact*" -o -name "*pact*" \) 2>/dev/null \
        | grep "\.java$" \
        | tr '\n' '|' \
        | sed 's/|$//' \
        || true)

# ─── Ruby / Bundler ──────────────────────────────────────────────────────────
elif [[ -f "Gemfile" ]]; then
    STACK="ruby"
    BUILD_FILE="Gemfile"

    if grep -qi "rails" Gemfile 2>/dev/null; then
        FRAMEWORK="rails"
    elif grep -qi "sinatra" Gemfile 2>/dev/null; then
        FRAMEWORK="sinatra"
    else
        FRAMEWORK="ruby"
    fi

    TEST_DIR="spec"

    if grep -qi "pact" Gemfile 2>/dev/null; then
        HAS_PACT="true"
    fi

    EXISTING_PACT_FILES=$(find spec -name "*pact*" 2>/dev/null \
        | tr '\n' '|' \
        | sed 's/|$//' \
        || true)

# ─── Node.js / TypeScript ────────────────────────────────────────────────────
elif [[ -f "package.json" ]]; then
    STACK="nodejs"
    BUILD_FILE="package.json"

    if grep -qi '"typescript"' package.json 2>/dev/null; then
        FRAMEWORK="typescript"
    elif [[ -f "tsconfig.json" ]]; then
        FRAMEWORK="typescript"
    else
        FRAMEWORK="javascript"
    fi

    TEST_DIR="src"

    if grep -qi '"@pact-foundation/pact"' package.json 2>/dev/null; then
        HAS_PACT="true"
    fi

    EXISTING_PACT_FILES=$(find . \( -path "*/src/*" -o -path "*/test/*" -o -path "*/tests/*" -o -path "*/spec/*" \) \
        \( -name "*.pact.spec.*" -o -name "*.pact.test.*" -o -name "*.pact.*" \) \
        -not -path "*/node_modules/*" \
        2>/dev/null \
        | tr '\n' '|' \
        | sed 's/|$//' \
        || true)
fi

# ─── Output ──────────────────────────────────────────────────────────────────
echo "STACK=$STACK"
echo "FRAMEWORK=$FRAMEWORK"
echo "TEST_DIR=$TEST_DIR"
echo "BUILD_FILE=$BUILD_FILE"
echo "HAS_PACT=$HAS_PACT"
echo "JAVA_BASE_PACKAGE=$JAVA_BASE_PACKAGE"
echo "EXISTING_PACT_FILES=$EXISTING_PACT_FILES"
