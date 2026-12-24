import {
  Configuration,
  AiRagApi,
  CommerceOpsApi,
  FeedingVisionApi,
  IdentityApi,
  IotDeviceApi,
  NotificationApi,
  PondConfigApi,
} from './generated';

import { REST_API_BASE_URL } from './gateway';

export const apiConfiguration = new Configuration({
  basePath: REST_API_BASE_URL,
});

export const api = Object.freeze({
  identity: new IdentityApi(apiConfiguration),

  pondConfig: new PondConfigApi(apiConfiguration),

  iotDevice: new IotDeviceApi(apiConfiguration),

  commerceOps: new CommerceOpsApi(apiConfiguration),

  notification: new NotificationApi(apiConfiguration),

  feedingVision: new FeedingVisionApi(apiConfiguration),

  aiRag: new AiRagApi(apiConfiguration),
});