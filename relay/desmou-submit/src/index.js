// Worker entry: only the default handler is exported here (see src/relay.js).
import { handle } from './relay.js';

export default { fetch: handle };
