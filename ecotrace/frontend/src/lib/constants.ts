// Cloud providers and their regions
export const CLOUD_PROVIDERS = ['AWS', 'GCP', 'Azure', 'DigitalOcean', 'Other'] as const

export const REGIONS_BY_PROVIDER: Record<string, { label: string; value: string }[]> = {
  AWS: [
    { label: 'US East (N. Virginia)', value: 'us-east-1' },
    { label: 'US East (Ohio)', value: 'us-east-2' },
    { label: 'US West (N. California)', value: 'us-west-1' },
    { label: 'US West (Oregon)', value: 'us-west-2' },
    { label: 'Asia Pacific (Mumbai)', value: 'ap-south-1' },
    { label: 'Asia Pacific (Singapore)', value: 'ap-southeast-1' },
    { label: 'Asia Pacific (Sydney)', value: 'ap-southeast-2' },
    { label: 'Asia Pacific (Tokyo)', value: 'ap-northeast-1' },
    { label: 'Asia Pacific (Seoul)', value: 'ap-northeast-2' },
    { label: 'EU (Ireland)', value: 'eu-west-1' },
    { label: 'EU (London)', value: 'eu-west-2' },
    { label: 'EU (Paris)', value: 'eu-west-3' },
    { label: 'EU (Frankfurt)', value: 'eu-central-1' },
    { label: 'EU (Stockholm)', value: 'eu-north-1' },
    { label: 'Canada (Central)', value: 'ca-central-1' },
    { label: 'South America (São Paulo)', value: 'sa-east-1' },
    { label: 'Middle East (Bahrain)', value: 'me-south-1' },
    { label: 'Africa (Cape Town)', value: 'af-south-1' },
  ],
  GCP: [
    { label: 'US Central (Iowa)', value: 'us-central1' },
    { label: 'US East (South Carolina)', value: 'us-east1' },
    { label: 'US West (Oregon)', value: 'us-west1' },
    { label: 'Europe West (Belgium)', value: 'europe-west1' },
    { label: 'Europe West (Netherlands)', value: 'europe-west4' },
    { label: 'Asia East (Taiwan)', value: 'asia-east1' },
    { label: 'Asia South (Mumbai)', value: 'asia-south1' },
    { label: 'Asia Southeast (Singapore)', value: 'asia-southeast1' },
  ],
  Azure: [
    { label: 'East US', value: 'eastus' },
    { label: 'East US 2', value: 'eastus2' },
    { label: 'West US', value: 'westus' },
    { label: 'West Europe', value: 'westeurope' },
    { label: 'North Europe', value: 'northeurope' },
    { label: 'Southeast Asia', value: 'southeastasia' },
    { label: 'East Asia', value: 'eastasia' },
    { label: 'India Central', value: 'centralindia' },
  ],
  DigitalOcean: [
    { label: 'New York 1', value: 'nyc1' },
    { label: 'New York 3', value: 'nyc3' },
    { label: 'San Francisco 3', value: 'sfo3' },
    { label: 'Amsterdam 3', value: 'ams3' },
    { label: 'Singapore 1', value: 'sgp1' },
    { label: 'London 1', value: 'lon1' },
    { label: 'Bangalore 1', value: 'blr1' },
  ],
  Other: [
    { label: 'Custom Region', value: 'custom' },
  ],
}

export const INSTANCE_TYPES = [
  // t3 family (general purpose burstable)
  { label: 't3.nano (2 vCPU, 0.5 GB)', value: 't3.nano' },
  { label: 't3.micro (2 vCPU, 1 GB)', value: 't3.micro' },
  { label: 't3.small (2 vCPU, 2 GB)', value: 't3.small' },
  { label: 't3.medium (2 vCPU, 4 GB)', value: 't3.medium' },
  { label: 't3.large (2 vCPU, 8 GB)', value: 't3.large' },
  { label: 't3.xlarge (4 vCPU, 16 GB)', value: 't3.xlarge' },
  { label: 't3.2xlarge (8 vCPU, 32 GB)', value: 't3.2xlarge' },
  // m5 family (general purpose)
  { label: 'm5.large (2 vCPU, 8 GB)', value: 'm5.large' },
  { label: 'm5.xlarge (4 vCPU, 16 GB)', value: 'm5.xlarge' },
  { label: 'm5.2xlarge (8 vCPU, 32 GB)', value: 'm5.2xlarge' },
  { label: 'm5.4xlarge (16 vCPU, 64 GB)', value: 'm5.4xlarge' },
  // c5 family (compute optimised)
  { label: 'c5.large (2 vCPU, 4 GB)', value: 'c5.large' },
  { label: 'c5.xlarge (4 vCPU, 8 GB)', value: 'c5.xlarge' },
  { label: 'c5.2xlarge (8 vCPU, 16 GB)', value: 'c5.2xlarge' },
  { label: 'c5.4xlarge (16 vCPU, 32 GB)', value: 'c5.4xlarge' },
  // r5 family (memory optimised)
  { label: 'r5.large (2 vCPU, 16 GB)', value: 'r5.large' },
  { label: 'r5.xlarge (4 vCPU, 32 GB)', value: 'r5.xlarge' },
  { label: 'r5.2xlarge (8 vCPU, 64 GB)', value: 'r5.2xlarge' },
  // g4dn family (GPU)
  { label: 'g4dn.xlarge (4 vCPU, 16 GB, 1 GPU)', value: 'g4dn.xlarge' },
  { label: 'g4dn.2xlarge (8 vCPU, 32 GB, 1 GPU)', value: 'g4dn.2xlarge' },
]

export const AI_PROVIDERS = [
  { label: 'None', value: 'none' },
  { label: 'OpenAI', value: 'openai' },
  { label: 'Anthropic', value: 'anthropic' },
  { label: 'Google (Gemini)', value: 'gemini' },
]

export const PROJECT_TYPES = [
  { label: 'Full Stack', value: 'fullstack' },
  { label: 'Backend / API', value: 'backend' },
  { label: 'Frontend', value: 'frontend' },
  { label: 'ML / Data Science', value: 'ml' },
  { label: 'Microservices', value: 'microservices' },
  { label: 'Mobile', value: 'mobile' },
]
