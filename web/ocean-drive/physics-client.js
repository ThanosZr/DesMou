// One worker request can be in flight. A reset invalidates every older pose.
export function startVehicleWorker(start,laneCenter,signal,onPose,onFailure) {
  return new Promise((resolve,reject) => {
    if (signal.aborted) { reject(signal.reason); return; }
    const worker = new Worker('/scene/physics-worker.js',{ type:'module' });
    let generation = 0, pending = true, elapsed = 0, correction = null;
    let ready = false, closed = false, watchdog = 0;
    const close = () => {
      if (closed) return;
      closed = true;
      clearTimeout(watchdog);
      signal.removeEventListener('abort',cancel);
      worker.terminate();
    };
    const fail = error => {
      if (closed) return;
      close();
      if (ready) onFailure(error);
      else reject(error);
    };
    const cancel = () => {
      close();
      if (!ready) reject(signal.reason);
    };
    const send = message => {
      pending = true;
      clearTimeout(watchdog);
      watchdog = setTimeout(() => fail(Error('The vehicle worker did not answer.')),12000);
      worker.postMessage({ ...message, generation });
    };
    const client = {
      step(dt,command) {
        elapsed = Math.min(.1,elapsed+dt);
        if (pending || elapsed <= 0) return;
        send({ type:'vehicle-step', seconds:elapsed, command, correction });
        elapsed = 0;
        correction = null;
      },
      correct(position) { correction = position; },
      reset(pose) {
        generation++;
        elapsed = 0;
        correction = null;
        send({ type:'vehicle-reset', start:pose, laneCenter });
      },
      close,
    };
    worker.onmessage = ({ data }) => {
      if (closed || data.generation !== generation) return;
      clearTimeout(watchdog);
      pending = false;
      if (data.type === 'error') { fail(Error(data.error)); return; }
      if (!ready) {
        ready = true;
        resolve(client);
        return;
      }
      onPose(data.pose);
    };
    worker.onerror = event => fail(Error(event.message));
    signal.addEventListener('abort',cancel,{once:true});
    send({ type:'vehicle-open', start, laneCenter });
  });
}
