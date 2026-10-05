// Blue-green CI/CD pipeline for TrailFinder.
// Each stage calls a small script in scripts/, so you can also run every step by hand.
pipeline {
    agent any

    options {
        disableConcurrentBuilds()          // two deploys at once would fight over blue/green
        buildDiscarder(logRotator(numToKeepStr: '20'))
    }

    triggers {
        // Check GitHub for new commits every ~2 minutes.
        // (A GitHub webhook is faster, but GitHub can't reach Jenkins on localhost without a tunnel.)
        pollSCM('H/2 * * * *')
    }

    environment {
        APP_VERSION = "1.0.${BUILD_NUMBER}"
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
                sh 'rm -rf .deploy reports'
            }
        }

        stage('Unit tests') {
            steps {
                sh 'bash scripts/unit-tests.sh'
            }
            post {
                always { junit allowEmptyResults: true, testResults: 'reports/unit/*.xml' }
            }
        }

        stage('Build images') {
            steps {
                sh 'bash scripts/build.sh "$APP_VERSION"'
            }
        }

        stage('Deploy to idle colour') {
            steps {
                sh 'bash scripts/deploy-idle.sh "$APP_VERSION"'
                script {
                    env.LIVE_COLOR = readFile('.deploy/live').trim()
                    env.TARGET_COLOR = readFile('.deploy/target').trim()
                    currentBuild.description = "v${env.APP_VERSION}: ${env.LIVE_COLOR} -> ${env.TARGET_COLOR}"
                }
            }
        }

        stage('Selenium: functional + visual') {
            steps {
                sh 'bash scripts/run-ui-tests.sh "$TARGET_COLOR"'
            }
            post {
                always {
                    junit allowEmptyResults: true, testResults: 'reports/ui/*.xml'
                    archiveArtifacts allowEmptyArchive: true, artifacts: 'reports/ui/**'
                }
            }
        }

        stage('Switch traffic') {
            steps {
                sh 'bash scripts/switch-traffic.sh "$TARGET_COLOR"'
            }
        }
    }

    post {
        success {
            echo "✅ v${env.APP_VERSION} is live on ${env.TARGET_COLOR} → http://localhost:8080"
        }
        failure {
            echo '❌ Pipeline failed. Rolling back so users stay on the last good version.'
            sh 'bash scripts/rollback.sh'
        }
    }
}
