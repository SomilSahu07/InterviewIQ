// Uses existing Container Apps environment, identity, registry, PostgreSQL, Key Vault and storage.
param location string = resourceGroup().location
param environmentId string
param identityId string
param identityClientId string
param webPullIdentityId string
param registryHost string
param apiImage string
param webImage string
param apiName string = 'interviewiq-api'
param webName string = 'interviewiq-web'
param appOrigin string
param dbSecretUrl string
param blobServiceUrl string
param resumeContainer string = 'resumes'
param publicWeb bool = false

var assignedIdentity = {
  type: 'UserAssigned'
  userAssignedIdentities: {
    '${identityId}': {}
  }
}
var registries = [
  {
    server: registryHost
    identity: identityId
  }
]

resource api 'Microsoft.App/containerApps@2024-03-01' = {
  name: apiName
  location: location
  identity: assignedIdentity
  properties: {
    managedEnvironmentId: environmentId
    configuration: {
      activeRevisionsMode: 'Single'
      registries: registries
      secrets: [
        {
          name: 'db-url'
          keyVaultUrl: dbSecretUrl
          identity: identityId
        }
      ]
      ingress: {
        external: false
        targetPort: 8000
        allowInsecure: false
      }
    }
    template: {
      containers: [
        {
          name: 'api'
          image: apiImage
          resources: { cpu: json('1'), memory: '2Gi' }
          env: [
            { name: 'APP_ENV', value: 'production' }
            { name: 'APP_ORIGIN', value: appOrigin }
            { name: 'DATABASE_URL', secretRef: 'db-url' }
            { name: 'AZURE_CLIENT_ID', value: identityClientId }
            { name: 'STORAGE_BACKEND', value: 'azure' }
            { name: 'AZURE_STORAGE_ACCOUNT_URL', value: blobServiceUrl }
            { name: 'AZURE_STORAGE_CONTAINER', value: resumeContainer }
          ]
          probes: [
            {
              type: 'Readiness'
              httpGet: { path: '/api/health', port: 8000 }
              periodSeconds: 10
            }
          ]
        }
      ]
      scale: { minReplicas: 1, maxReplicas: 1 }
    }
  }
}

resource web 'Microsoft.App/containerApps@2024-03-01' = {
  name: webName
  location: location
  identity: { type: 'UserAssigned', userAssignedIdentities: { '${webPullIdentityId}': {} } }
  properties: {
    managedEnvironmentId: environmentId
    configuration: {
      activeRevisionsMode: 'Single'
      registries: [ { server: registryHost, identity: webPullIdentityId } ]
      ingress: {
        external: publicWeb
        targetPort: 3000
        allowInsecure: false
      }
    }
    template: {
      containers: [
        {
          name: 'web'
          image: webImage
          resources: { cpu: json('0.5'), memory: '1Gi' }
          env: [
            { name: 'API_URL', value: 'https://${api.properties.configuration.ingress.fqdn}' }
          ]
        }
      ]
      scale: { minReplicas: 1, maxReplicas: 2 }
    }
  }
}
