import asyncio
import ipaddress
import socket
import sys, time

LOG = open("/Users/a997/Library/Application Support/Mossdock IPv6/relay-conn.log", "a", buffering=1)

def log(msg):
    LOG.write(time.strftime("[%Y-%m-%d %H:%M:%S] ") + msg + "\n")

async def pipe(reader, writer):
    while data := await reader.read(65536):
        writer.write(data)
        await writer.drain()
    if writer.can_write_eof():
        writer.write_eof()

LOCAL_OK = {"::1", "::ffff:127.0.0.1"}

async def relay(client_reader, client_writer):
    local = client_writer.get_extra_info("sockname")[0]
    peer = client_writer.get_extra_info("peername")
    if local not in {"::1", "::ffff:127.0.0.1"}:
        log(f"accept local={local} peer={peer[0] if peer else '?'}")
    # 允许本机回环，便于自检；外网连接仍然只接受全局地址
    if local not in LOCAL_OK and not ipaddress.IPv6Address(local).is_global:
        client_writer.close()
        return
    upstream_writer = None
    try:
        upstream_reader, upstream_writer = await asyncio.open_connection('127.0.0.1',18443)
        await asyncio.gather(pipe(client_reader, upstream_writer), pipe(upstream_reader, client_writer))
    except (ConnectionError, OSError) as exc:
        log(f"relay error {type(exc).__name__}: {exc}")
    finally:
        client_writer.close()
        if upstream_writer is not None:
            upstream_writer.close()

async def main():
    sock = socket.socket(socket.AF_INET6)
    sock.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 1)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind(('::', 443))
    server = await asyncio.start_server(relay, sock=sock)
    async with server:
        await server.serve_forever()

asyncio.run(main())
